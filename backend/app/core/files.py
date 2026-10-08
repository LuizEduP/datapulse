"""Leitura de arquivos tabulares enviados pelo usuário.

Compartilhado pelas rotas de análise (Spec 0007) e de datasets
(Spec 0056 — persistência). Centraliza extensões aceitas, limite de
tamanho e as mensagens amigáveis de erro, para que qualquer rota que
receba uma planilha responda da mesma forma.

Exceções:
- `UnsupportedFormatError` — extensão fora de {.csv, .xlsx} (HTTP 400).
- `FileTooLargeError` — arquivo acima do limite (HTTP 413).
- `InvalidTableError` — conteúdo ilegível ou planilha vazia (HTTP 400).
"""

from io import BytesIO

import pandas as pd

# Extensões aceitas e limite de tamanho do upload (10 MB).
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
UNSUPPORTED_FILE = "Formato não suportado. Envie um arquivo .csv ou .xlsx."
EMPTY_DATASET = "A planilha está vazia ou não pôde ser lida como tabela."
FILE_TOO_LARGE = "Arquivo muito grande. O limite é 10 MB."


class UnsupportedFormatError(ValueError):
    """Extensão do arquivo fora das aceitas."""


class FileTooLargeError(ValueError):
    """Arquivo acima do limite permitido."""


class InvalidTableError(ValueError):
    """Conteúdo não pôde ser lido como tabela (ou está vazio)."""


def file_extension(filename: str) -> str:
    """Devolve a extensão em minúsculas com ponto (ex.: `.csv`) ou vazia."""
    if "." not in filename:
        return ""
    return "." + filename.rsplit(".", 1)[-1].lower()


def read_table(content: bytes, filename: str) -> pd.DataFrame:
    """Lê o conteúdo de um CSV/XLSX e devolve um `DataFrame`.

    Levanta as exceções deste módulo com mensagens prontas para a UI.
    """
    extension = file_extension(filename)
    if extension not in ALLOWED_EXTENSIONS:
        raise UnsupportedFormatError(UNSUPPORTED_FILE)

    if len(content) > MAX_UPLOAD_BYTES:
        raise FileTooLargeError(FILE_TOO_LARGE)

    try:
        if extension == ".csv":
            # utf-8-sig cobre BOM do Excel; fallback latin-1 para CSVs antigos.
            try:
                df = pd.read_csv(BytesIO(content))
            except UnicodeDecodeError:
                df = pd.read_csv(BytesIO(content), encoding="latin-1")
        else:
            df = pd.read_excel(BytesIO(content), engine="openpyxl")
    except Exception as exc:
        raise InvalidTableError(EMPTY_DATASET) from exc

    if df.empty or df.shape[1] == 0:
        raise InvalidTableError(EMPTY_DATASET)

    # Normaliza nomes de colunas para strings preservando a ordem.
    df.columns = [str(col) for col in df.columns]
    return df
