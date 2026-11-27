"""Rotas de análise de datasets.

Spec 0007 — Dashboard de análise:
- `GET /analysis/iris` devolve a análise da base Iris embarcada (demo visual).
- `POST /analysis/upload` recebe uma planilha (CSV/XLSX) e devolve a mesma
  análise; arquivos inválidos retornam 400 com mensagem amigável.

A leitura do arquivo é compartilhada com a Spec 0056 via `app.core.files`,
mantendo as mesmas mensagens de erro (e os mesmos códigos HTTP) desta Spec.

As rotas exigem usuário logado (Spec 0059).
"""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.analysis import analyze_dataframe, load_iris_dataset
from app.core.deps import get_current_user
from app.core.files import (
    FileTooLargeError,
    InvalidTableError,
    UnsupportedFormatError,
    read_table,
)
from app.schemas.analysis import DatasetAnalysis

router = APIRouter(
    prefix="/analysis", tags=["analysis"], dependencies=[Depends(get_current_user)]
)


@router.get(
    "/iris",
    response_model=DatasetAnalysis,
    status_code=status.HTTP_200_OK,
    summary="Análise da base Iris (demonstração)",
)
def analyze_iris() -> DatasetAnalysis:
    """Devolve a análise da base Iris clássica (150 linhas, 5 colunas)."""
    df = load_iris_dataset()
    payload = analyze_dataframe(df, source="iris", filename="iris.csv")
    return DatasetAnalysis.model_validate(payload)


@router.post(
    "/upload",
    response_model=DatasetAnalysis,
    status_code=status.HTTP_200_OK,
    summary="Envia uma planilha e devolve a análise",
)
async def upload_dataset(file: UploadFile = File(...)) -> DatasetAnalysis:
    """Lê um CSV/XLSX enviado e devolve o perfil exploratório completo."""
    filename = file.filename or "arquivo"
    content = await file.read()

    try:
        df = read_table(content, filename)
    except UnsupportedFormatError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)
        )
    except InvalidTableError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    payload = analyze_dataframe(df, source="upload", filename=filename)
    return DatasetAnalysis.model_validate(payload)
