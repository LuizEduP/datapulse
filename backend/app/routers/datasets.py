"""Rotas de datasets persistidos, consulta e exportação.

Spec 0056 — Persistência e listagem de datasets:
- `POST /datasets` recebe uma planilha (CSV/XLSX), salva e devolve metadados
  + análise completa.
- `POST /datasets/iris` persiste a base demo (reutiliza se já existir).
- `GET /datasets` lista as bases salvas; `GET /datasets/{id}` devolve os
  metadados; `GET /datasets/{id}/analysis` reprocessa a análise salva.
- `DELETE /datasets/{id}` apaga a base e seus presets.

Spec 0057 — Exportação customizada de planilhas:
- `POST /datasets/{id}/query` aplica colunas + filtros e devolve uma amostra
  (o mesmo resultado que será exportado).
- `POST /datasets/{id}/export` gera o arquivo (CSV/XLSX) para download.
- Presets em `/datasets/{id}/presets` guardam a configuração de exportação.

Observação: as rotas seguem abertas como as de análise no MVP; o isolamento
por usuário/JWT vem na Spec 0006+.
"""

import re
from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.analysis import IRIS_CSV_PATH, analyze_dataframe, load_iris_dataset
from app.core.files import (
    FileTooLargeError,
    InvalidTableError,
    UnsupportedFormatError,
    file_extension,
    read_table,
)
from app.core.query import QueryError, apply_filters, build_export, select_columns
from app.database import get_db
from app.models import Dataset, ExportPreset
from app.schemas.analysis import DatasetAnalysis
from app.schemas.dataset import (
    DatasetCreated,
    DatasetExportRequest,
    DatasetOut,
    DatasetQueryRequest,
    DatasetQueryResponse,
    ExportPresetCreate,
    ExportPresetOut,
)

router = APIRouter(prefix="/datasets", tags=["datasets"])

# Quantidade de linhas devolvidas na amostra da consulta (preview do export).
QUERY_PREVIEW_ROWS = 50
DATASET_NOT_FOUND = "Dataset não encontrado."
XLSX_MEDIA_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


def _get_dataset(db: Session, dataset_id: int) -> Dataset:
    """Busca o dataset ou devolve 404 com mensagem amigável."""
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=DATASET_NOT_FOUND)
    return dataset


def _load_dataframe(dataset: Dataset) -> pd.DataFrame:
    """Relê o arquivo persistido como `DataFrame` (reaproveita o parse)."""
    try:
        return read_table(dataset.content, dataset.filename)
    except (UnsupportedFormatError, InvalidTableError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _json_safe(value: Any) -> Any:
    """Converte valores do pandas em tipos JSON (mesma regra da Spec 0007)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if pd.isna(value):
        return None
    if isinstance(value, (int, float, str, bool)):
        return value
    if hasattr(value, "item"):
        try:
            return _json_safe(value.item())
        except (ValueError, AttributeError):
            pass
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return str(value)


def _analysis_payload(df: pd.DataFrame, dataset: Dataset) -> DatasetAnalysis:
    """Gera a análise completa de um dataset persistido."""
    payload = analyze_dataframe(df, source=dataset.source, filename=dataset.filename)
    return DatasetAnalysis.model_validate(payload)


def _save_dataset(
    db: Session, *, content: bytes, filename: str, source: str
) -> tuple[Dataset, pd.DataFrame]:
    """Persiste o arquivo com o resumo das dimensões (Spec 0056)."""
    df = read_table(content, filename)
    dataset = Dataset(
        filename=filename,
        format=file_extension(filename).lstrip("."),
        source=source,
        content=content,
        row_count=int(df.shape[0]),
        column_count=int(df.shape[1]),
        column_names=list(df.columns),
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    return dataset, df


@router.post(
    "",
    response_model=DatasetCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Envia uma planilha, persiste e devolve a análise",
)
async def create_dataset(
    file: UploadFile = File(...), db: Session = Depends(get_db)
) -> DatasetCreated:
    """Salva o CSV/XLSX enviado e devolve metadados + análise (Spec 0056)."""
    filename = file.filename or "arquivo"
    content = await file.read()

    try:
        dataset, df = _save_dataset(db, content=content, filename=filename, source="upload")
    except UnsupportedFormatError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)
        )
    except InvalidTableError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    return DatasetCreated(
        dataset=DatasetOut.model_validate(dataset),
        analysis=_analysis_payload(df, dataset),
    )


@router.post(
    "/iris",
    response_model=DatasetCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Persiste a base Iris (demo) para consulta/exportação",
)
def create_iris_dataset(db: Session = Depends(get_db)) -> DatasetCreated:
    """Cria (ou reutiliza) um dataset a partir da base Iris embarcada.

    Assim a base de demonstração também entra na listagem e pode ser
    consultada/exportada como qualquer upload.
    """
    existing = db.scalar(
        select(Dataset).where(Dataset.filename == "iris.csv", Dataset.source == "iris")
    )
    if existing is not None:
        return DatasetCreated(
            dataset=DatasetOut.model_validate(existing),
            analysis=_analysis_payload(load_iris_dataset(), existing),
        )

    content = IRIS_CSV_PATH.read_bytes()
    dataset, df = _save_dataset(db, content=content, filename="iris.csv", source="iris")
    return DatasetCreated(
        dataset=DatasetOut.model_validate(dataset),
        analysis=_analysis_payload(df, dataset),
    )


@router.get(
    "",
    response_model=list[DatasetOut],
    status_code=status.HTTP_200_OK,
    summary="Lista os datasets persistidos",
)
def list_datasets(db: Session = Depends(get_db)) -> list[DatasetOut]:
    """Devolve as bases salvas, mais recentes primeiro."""
    datasets = db.scalars(select(Dataset).order_by(Dataset.created_at.desc())).all()
    return [DatasetOut.model_validate(item) for item in datasets]


@router.get(
    "/{dataset_id}",
    response_model=DatasetOut,
    status_code=status.HTTP_200_OK,
    summary="Metadados de um dataset",
)
def get_dataset(dataset_id: int, db: Session = Depends(get_db)) -> DatasetOut:
    """Devolve os metadados (dimensões e colunas) de um dataset."""
    return DatasetOut.model_validate(_get_dataset(db, dataset_id))


@router.get(
    "/{dataset_id}/analysis",
    response_model=DatasetAnalysis,
    status_code=status.HTTP_200_OK,
    summary="Análise completa de um dataset persistido",
)
def get_dataset_analysis(
    dataset_id: int, db: Session = Depends(get_db)
) -> DatasetAnalysis:
    """Relê o arquivo salvo e devolve o mesmo payload da Spec 0007."""
    dataset = _get_dataset(db, dataset_id)
    return _analysis_payload(_load_dataframe(dataset), dataset)


@router.post(
    "/{dataset_id}/query",
    response_model=DatasetQueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Consulta colunas+filtros e devolve uma amostra",
)
def query_dataset(
    dataset_id: int,
    payload: DatasetQueryRequest,
    db: Session = Depends(get_db),
) -> DatasetQueryResponse:
    """Aplica a consulta e devolve até `QUERY_PREVIEW_ROWS` linhas.

    É a mesma lógica usada na exportação — o preview mostra exatamente
    o que será baixado (Spec 0057).
    """
    dataset = _get_dataset(db, dataset_id)
    df = _load_dataframe(dataset)

    try:
        filtered = apply_filters(df, payload.filters)
        result = select_columns(filtered, payload.columns)
    except QueryError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    total = int(result.shape[0])
    sample = result.head(QUERY_PREVIEW_ROWS)
    rows = [
        {str(key): _json_safe(value) for key, value in record.items()}
        for record in sample.to_dict(orient="records")
    ]
    return DatasetQueryResponse(
        columns=list(result.columns),
        rows=rows,
        total_rows=total,
        truncated=total > len(rows),
    )


@router.post(
    "/{dataset_id}/export",
    status_code=status.HTTP_200_OK,
    summary="Exporta a consulta como planilha (CSV/XLSX)",
)
def export_dataset(
    dataset_id: int,
    payload: DatasetExportRequest,
    db: Session = Depends(get_db),
) -> Response:
    """Gera o arquivo com as colunas/filtros escolhidos (Spec 0057)."""
    dataset = _get_dataset(db, dataset_id)
    df = _load_dataframe(dataset)

    try:
        filtered = apply_filters(df, payload.filters)
        result = select_columns(filtered, payload.columns)
        content, media_type = build_export(result, payload.format)
    except QueryError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    stem = dataset.filename.rsplit(".", 1)[0] or "dataset"
    filename = f"{_safe_filename(stem)}-export.{payload.format}"
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Row-Count": str(int(result.shape[0])),
        },
    )


def _safe_filename(name: str) -> str:
    """Remove caracteres estranhos para o header Content-Disposition."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")
    return cleaned or "export"


@router.get(
    "/{dataset_id}/presets",
    response_model=list[ExportPresetOut],
    status_code=status.HTTP_200_OK,
    summary="Lista os presets de exportação do dataset",
)
def list_presets(dataset_id: int, db: Session = Depends(get_db)) -> list[ExportPresetOut]:
    """Devolve os presets salvos (Spec 0057)."""
    _get_dataset(db, dataset_id)
    presets = db.scalars(
        select(ExportPreset)
        .where(ExportPreset.dataset_id == dataset_id)
        .order_by(ExportPreset.created_at.desc())
    ).all()
    return [ExportPresetOut.model_validate(item) for item in presets]


@router.post(
    "/{dataset_id}/presets",
    response_model=ExportPresetOut,
    status_code=status.HTTP_201_CREATED,
    summary="Salva um preset de exportação",
)
def create_preset(
    dataset_id: int,
    payload: ExportPresetCreate,
    db: Session = Depends(get_db),
) -> ExportPresetOut:
    """Guarda colunas + filtros + formato para repetir a consulta."""
    _get_dataset(db, dataset_id)
    preset = ExportPreset(
        dataset_id=dataset_id,
        name=payload.name,
        columns=payload.columns,
        filters=[item.model_dump() for item in payload.filters],
        format=payload.format,
    )
    db.add(preset)
    db.commit()
    db.refresh(preset)
    return ExportPresetOut.model_validate(preset)


@router.delete(
    "/{dataset_id}/presets/{preset_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove um preset de exportação",
)
def delete_preset(
    dataset_id: int, preset_id: int, db: Session = Depends(get_db)
) -> Response:
    """Apaga um preset salvo."""
    preset = db.get(ExportPreset, preset_id)
    if preset is None or preset.dataset_id != dataset_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=DATASET_NOT_FOUND)
    db.delete(preset)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)



@router.delete(
    "/{dataset_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove um dataset e seus presets",
)
def delete_dataset(dataset_id: int, db: Session = Depends(get_db)) -> Response:
    """Apaga o dataset persistido (e os presets associados)."""
    dataset = _get_dataset(db, dataset_id)
    db.delete(dataset)  # cascade de presets via relationship
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
