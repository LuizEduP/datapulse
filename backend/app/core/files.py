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

import csv
import re
from io import BytesIO, StringIO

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


# Separadores aceitos no CSV, na ordem de desempate.
CSV_DELIMITERS = (";", "\t", "|", ",")
# Caractere que não aparece em planilhas: lê o arquivo como coluna única.
NO_DELIMITER = "\x1f"
# Número no padrão brasileiro: 1234 · 1.234 · 7,5 · -1.234,56
_BR_NUMBER = r"[+-]?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?"
# Inteiro que pode ter ponto de milhar: 250 · 1.000 · 12.500.000
_BR_INTEGER = r"[+-]?(?:[1-9]\d{0,2}(?:\.\d{3})+|\d{1,3})"


def _decode(content: bytes) -> str:
    """utf-8-sig cobre o BOM do Excel; latin-1 cobre CSVs antigos."""
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("latin-1")


def _detect_delimiter(text: str) -> str:
    """Escolhe o separador que divide o cabeçalho e as linhas de forma igual."""
    sample = text[:65536]
    best: tuple[float, str] | None = None
    for delimiter in CSV_DELIMITERS:
        try:
            rows = [row for row in csv.reader(StringIO(sample), delimiter=delimiter) if row]
        except csv.Error:
            continue
        if len(text) > len(sample) and len(rows) > 1:
            rows = rows[:-1]  # a última linha da amostra pode estar cortada
        rows = rows[:50]
        if not rows or len(rows[0]) < 2:
            continue
        score = sum(len(row) == len(rows[0]) for row in rows) / len(rows)
        if best is None or score > best[0]:
            best = (score, delimiter)
    if best is not None:
        return best[1]

    # Coluna única: números com vírgula decimal não podem ser partidos ao meio.
    values = [line.strip() for line in sample.splitlines()[1:50] if line.strip()]
    if values and all(re.fullmatch(_BR_NUMBER, value) for value in values):
        return NO_DELIMITER
    return ","


def _apply_brazilian_numbers(df: pd.DataFrame, raw: pd.DataFrame) -> pd.DataFrame:
    """Converte colunas como "1.234,56" em números.

    `raw` é a mesma planilha lida como texto. Só há conversão quando alguma
    coluna prova o padrão brasileiro por ter vírgula decimal; nesse caso o
    ponto das colunas inteiras ("12.500") é tratado como milhar.
    """
    texts = {name: raw[name].dropna().str.strip() for name in raw.columns}

    def matches(name: str, pattern: str, marker: str) -> bool:
        values = texts[name]
        return (
            not values.empty
            and bool(values.str.fullmatch(pattern).all())
            and bool(values.str.contains(marker, regex=False).any())
        )

    decimals = [name for name in texts if matches(name, _BR_NUMBER, ",")]
    if not decimals:
        return df
    thousands = [
        name for name in texts if name not in decimals and matches(name, _BR_INTEGER, ".")
    ]
    for name in decimals + thousands:
        cleaned = (
            raw[name]
            .str.strip()
            .str.replace(".", "", regex=False)
            .str.replace(",", ".", regex=False)
        )
        df[name] = pd.to_numeric(cleaned)
    return df


def _read_csv(content: bytes) -> pd.DataFrame:
    """Lê CSV com `,`, `;`, tabulação ou `|`, inclusive o padrão do Excel brasileiro."""
    text = _decode(content)
    delimiter = _detect_delimiter(text)
    df = pd.read_csv(StringIO(text), sep=delimiter)
    # Em arquivos separados por vírgula o ponto já é o decimal.
    if delimiter in (";", NO_DELIMITER):
        raw = pd.read_csv(StringIO(text), sep=delimiter, dtype=str)
        df = _apply_brazilian_numbers(df, raw)
    return df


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
            df = _read_csv(content)
        else:
            df = pd.read_excel(BytesIO(content), engine="openpyxl")
    except Exception as exc:
        raise InvalidTableError(EMPTY_DATASET) from exc

    if df.empty or df.shape[1] == 0:
        raise InvalidTableError(EMPTY_DATASET)

    # Normaliza nomes de colunas para strings preservando a ordem.
    df.columns = [str(col) for col in df.columns]
    return df
