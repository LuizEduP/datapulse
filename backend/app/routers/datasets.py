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

Spec 0059 — Compartilhamento (todas as rotas exigem usuário logado):
- toda base enviada fica visível para qualquer usuário logado, que pode
  analisar, comentar e exportar;
- só quem enviou edita a análise ou remove a base;
- `GET /datasets?scope=mine|all&q=texto` lista e pesquisa;
- comentários em `/datasets/{id}/comments`;
- presets de exportação são privados de cada usuário.
"""

import math
import re
import unicodedata
from typing import Any, Literal

import pandas as pd
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session, defer, selectinload

from app.core.analysis import IRIS_CSV_PATH, analyze_dataframe, load_iris_dataset
from app.core.deps import get_current_user
from app.core.files import (
    FileTooLargeError,
    InvalidTableError,
    UnsupportedFormatError,
    file_extension,
    read_table,
)
from app.core.query import QueryError, apply_filters, build_export, select_columns
from app.database import get_db
from app.models import Dataset, DatasetComment, ExportPreset, User
from app.schemas.analysis import DatasetAnalysis
from app.schemas.dataset import (
    MAX_TEXT_LENGTH,
    CommentCreate,
    CommentOut,
    DatasetCreated,
    DatasetExportRequest,
    DatasetOut,
    DatasetQueryRequest,
    DatasetQueryResponse,
    DatasetUpdate,
    ExportPresetCreate,
    ExportPresetOut,
    PublicUser,
)

router = APIRouter(
    prefix="/datasets", tags=["datasets"], dependencies=[Depends(get_current_user)]
)

# Quantidade de linhas devolvidas na amostra da consulta (preview do export).
QUERY_PREVIEW_ROWS = 50
# Tamanho da coluna `datasets.filename`.
MAX_FILENAME_LENGTH = 255
DATASET_NOT_FOUND = "Dataset não encontrado."
NOT_OWNER = "Só quem enviou a base pode alterá-la ou removê-la."
COMMENT_NOT_FOUND = "Comentário não encontrado."
CANNOT_DELETE_COMMENT = "Você não pode excluir este comentário."
PRESET_NOT_FOUND = "Preset não encontrado."
ANALYSIS_FAILED = "Não foi possível analisar esta planilha."
IRIS_DESCRIPTION = "Base de demonstração Iris: 150 flores de 3 espécies."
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
    if isinstance(value, float) and math.isinf(value):
        return str(value)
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


def _comment_counts(db: Session, dataset_ids: list[int]) -> dict[int, int]:
    if not dataset_ids:
        return {}
    rows = db.execute(
        select(DatasetComment.dataset_id, func.count())
        .where(DatasetComment.dataset_id.in_(dataset_ids))
        .group_by(DatasetComment.dataset_id)
    ).all()
    return {dataset_id: count for dataset_id, count in rows}


def _dataset_out(dataset: Dataset, user: User, comment_count: int) -> DatasetOut:
    return DatasetOut(
        id=dataset.id,
        filename=dataset.filename,
        format=dataset.format,
        source=dataset.source,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        column_names=dataset.column_names,
        description=dataset.description,
        owner=PublicUser.model_validate(dataset.owner) if dataset.owner else None,
        is_owner=dataset.owner_id == user.id,
        comment_count=comment_count,
        created_at=dataset.created_at,
    )


def _single_dataset_out(db: Session, dataset: Dataset, user: User) -> DatasetOut:
    return _dataset_out(dataset, user, _comment_counts(db, [dataset.id]).get(dataset.id, 0))


def _get_own_dataset(db: Session, dataset_id: int, user: User) -> Dataset:
    dataset = _get_dataset(db, dataset_id)
    if dataset.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=NOT_OWNER)
    return dataset


def _normalize(text: str) -> str:
    """Minúsculas e sem acentos, para a busca encontrar "analise" em "Análise"."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _storable_filename(name: str) -> str:
    """Nome que o banco aceita (o PostgreSQL recusa texto longo e caractere nulo)."""
    name = name.replace("\x00", "")
    if len(name) <= MAX_FILENAME_LENGTH:
        return name
    extension = file_extension(name)
    return name[: MAX_FILENAME_LENGTH - len(extension)] + extension


def _save_dataset(
    db: Session,
    *,
    content: bytes,
    filename: str,
    source: str,
    owner: User | None,
    description: str,
) -> tuple[Dataset, DatasetAnalysis]:
    """Analisa e só então persiste, para não publicar uma base que quebra a tela."""
    df = read_table(content, filename)
    try:
        analysis = DatasetAnalysis.model_validate(
            analyze_dataframe(df, source=source, filename=filename)
        )
    except Exception as exc:
        raise InvalidTableError(ANALYSIS_FAILED) from exc

    dataset = Dataset(
        filename=filename,
        format=file_extension(filename).lstrip("."),
        source=source,
        content=content,
        row_count=int(df.shape[0]),
        column_count=int(df.shape[1]),
        column_names=list(df.columns),
        owner_id=owner.id if owner else None,
        description=description,
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    return dataset, analysis


@router.post(
    "",
    response_model=DatasetCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Envia uma planilha, publica e devolve a análise",
)
async def create_dataset(
    file: UploadFile = File(...),
    description: str = Form("", max_length=MAX_TEXT_LENGTH),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DatasetCreated:
    """Salva o CSV/XLSX enviado e devolve metadados + análise (Specs 0056/0059)."""
    filename = _storable_filename(file.filename or "arquivo")
    content = await file.read()

    try:
        dataset, analysis = _save_dataset(
            db,
            content=content,
            filename=filename,
            source="upload",
            owner=user,
            description=description.replace("\x00", "").strip(),
        )
    except UnsupportedFormatError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)
        )
    except InvalidTableError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    return DatasetCreated(dataset=_dataset_out(dataset, user, 0), analysis=analysis)


@router.post(
    "/iris",
    response_model=DatasetCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Persiste a base Iris (demo) para consulta/exportação",
)
def create_iris_dataset(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> DatasetCreated:
    """Cria (ou reutiliza) a base Iris, que pertence ao sistema (sem dono)."""
    existing = db.scalar(
        select(Dataset).where(Dataset.filename == "iris.csv", Dataset.source == "iris")
    )
    if existing is not None:
        return DatasetCreated(
            dataset=_single_dataset_out(db, existing, user),
            analysis=_analysis_payload(load_iris_dataset(), existing),
        )

    dataset, analysis = _save_dataset(
        db,
        content=IRIS_CSV_PATH.read_bytes(),
        filename="iris.csv",
        source="iris",
        owner=None,
        description=IRIS_DESCRIPTION,
    )
    return DatasetCreated(dataset=_dataset_out(dataset, user, 0), analysis=analysis)


@router.get(
    "",
    response_model=list[DatasetOut],
    status_code=status.HTTP_200_OK,
    summary="Lista e pesquisa as bases",
)
def list_datasets(
    scope: Literal["mine", "all"] = "all",
    q: str = Query("", max_length=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[DatasetOut]:
    """Mais recentes primeiro. `q` busca em nome, análise, autor e colunas."""
    statement = (
        select(Dataset)
        .options(defer(Dataset.content), selectinload(Dataset.owner))
        .order_by(Dataset.created_at.desc(), Dataset.id.desc())
    )
    if scope == "mine":
        statement = statement.where(Dataset.owner_id == user.id)
    datasets = list(db.scalars(statement).all())

    term = _normalize(q.strip())
    if term:
        # Filtro em Python: suficiente para o volume do MVP e ignora acentos.
        datasets = [
            item
            for item in datasets
            if term
            in _normalize(
                " ".join(
                    [
                        item.filename,
                        item.description,
                        item.owner.name if item.owner else "",
                        *item.column_names,
                    ]
                )
            )
        ]

    counts = _comment_counts(db, [item.id for item in datasets])
    return [_dataset_out(item, user, counts.get(item.id, 0)) for item in datasets]


@router.get(
    "/{dataset_id}",
    response_model=DatasetOut,
    status_code=status.HTTP_200_OK,
    summary="Metadados de um dataset",
)
def get_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DatasetOut:
    return _single_dataset_out(db, _get_dataset(db, dataset_id), user)


@router.patch(
    "/{dataset_id}",
    response_model=DatasetOut,
    summary="Edita a análise escrita (somente o dono)",
)
def update_dataset(
    dataset_id: int,
    payload: DatasetUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DatasetOut:
    dataset = _get_own_dataset(db, dataset_id, user)
    dataset.description = payload.description
    db.commit()
    db.refresh(dataset)
    return _single_dataset_out(db, dataset, user)


def _comment_out(comment: DatasetComment, dataset: Dataset, user: User) -> CommentOut:
    return CommentOut(
        id=comment.id,
        body=comment.body,
        author=PublicUser.model_validate(comment.author),
        can_delete=user.id in (comment.user_id, dataset.owner_id),
        created_at=comment.created_at,
    )


@router.get(
    "/{dataset_id}/comments",
    response_model=list[CommentOut],
    summary="Lista os comentários da base",
)
def list_comments(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[CommentOut]:
    dataset = _get_dataset(db, dataset_id)
    comments = db.scalars(
        select(DatasetComment)
        .options(selectinload(DatasetComment.author))
        .where(DatasetComment.dataset_id == dataset_id)
        .order_by(DatasetComment.created_at, DatasetComment.id)
    ).all()
    return [_comment_out(item, dataset, user) for item in comments]


@router.post(
    "/{dataset_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Comenta uma base",
)
def create_comment(
    dataset_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> CommentOut:
    dataset = _get_dataset(db, dataset_id)
    comment = DatasetComment(dataset_id=dataset.id, user_id=user.id, body=payload.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return _comment_out(comment, dataset, user)


@router.delete(
    "/{dataset_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Exclui um comentário (autor dele ou dono da base)",
)
def delete_comment(
    dataset_id: int,
    comment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    dataset = _get_dataset(db, dataset_id)
    comment = db.get(DatasetComment, comment_id)
    if comment is None or comment.dataset_id != dataset_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=COMMENT_NOT_FOUND)
    if user.id not in (comment.user_id, dataset.owner_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=CANNOT_DELETE_COMMENT)
    db.delete(comment)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
def list_presets(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ExportPresetOut]:
    """Devolve os presets do usuário logado (Spec 0057)."""
    _get_dataset(db, dataset_id)
    presets = db.scalars(
        select(ExportPreset)
        .where(ExportPreset.dataset_id == dataset_id, ExportPreset.user_id == user.id)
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
    user: User = Depends(get_current_user),
) -> ExportPresetOut:
    """Guarda colunas + filtros + formato para repetir a consulta."""
    _get_dataset(db, dataset_id)
    preset = ExportPreset(
        dataset_id=dataset_id,
        user_id=user.id,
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
    dataset_id: int,
    preset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    """Apaga um preset salvo pelo próprio usuário."""
    preset = db.get(ExportPreset, preset_id)
    if preset is None or preset.dataset_id != dataset_id or preset.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=PRESET_NOT_FOUND)
    db.delete(preset)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)



@router.delete(
    "/{dataset_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove um dataset, seus presets e comentários (somente o dono)",
)
def delete_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    dataset = _get_own_dataset(db, dataset_id, user)
    db.delete(dataset)  # cascade de presets e comentários via relationship
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
