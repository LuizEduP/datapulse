"""Consulta e exportação de datasets (Spec 0057).

Funções reutilizadas pela pré-visualização (`POST /datasets/{id}/query`) e
pela exportação (`POST /datasets/{id}/export`), para que o usuário veja
exatamente o resultado que vai baixar:

- `apply_filters` aplica os filtros de uma consulta à base.
- `select_columns` mantém apenas as colunas escolhidas, na ordem pedida.
- `build_export` gera os bytes do arquivo (CSV com BOM ou XLSX).

Erros de consulta (coluna inexistente, valor inválido, formato
desconhecido) são sinalizados com `QueryError`; a rota converte em 400.
"""

from io import BytesIO
from typing import Sequence

import pandas as pd

from app.schemas.dataset import DatasetFilter

# Operadores suportados pelos filtros.
FILTER_OPS = {
    "eq",
    "ne",
    "contains",
    "gt",
    "gte",
    "lt",
    "lte",
    "between",
    "is_null",
    "not_null",
}

# Formatos de exportação aceitos.
EXPORT_FORMATS = {"csv", "xlsx"}


class QueryError(ValueError):
    """Problema na consulta/filtros, com mensagem amigável para a UI."""


def _column(df: pd.DataFrame, name: str) -> pd.Series:
    """Devolve a coluna ou falha com mensagem amigável se ela não existir."""
    if name not in df.columns:
        raise QueryError(f"Coluna '{name}' não existe nesta base.")
    return df[name]


def _as_number(value, *, label: str) -> float:
    """Converte um valor de filtro em número, com erro amigável."""
    if isinstance(value, bool) or value is None:
        raise QueryError(f"O filtro {label} precisa de um valor numérico.")
    try:
        return float(value)
    except (TypeError, ValueError):
        raise QueryError(f"O filtro {label} precisa de um valor numérico.") from None


_TRUE_WORDS = {"true", "verdadeiro", "sim", "v", "1"}
_FALSE_WORDS = {"false", "falso", "não", "nao", "f", "0"}


def _is_boolean(series: pd.Series) -> bool:
    """Inclui colunas booleanas com vazios, que o pandas guarda como `object`."""
    return (
        pd.api.types.is_bool_dtype(series.dtype)
        or pd.api.types.infer_dtype(series, skipna=True) == "boolean"
    )


def _as_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    text = str(value).strip().casefold()
    if text in _TRUE_WORDS:
        return True
    if text in _FALSE_WORDS:
        return False
    raise QueryError("Em coluna booleana, use verdadeiro ou falso.")


def _eq_mask(series: pd.Series, value) -> pd.Series:
    """Máscara de igualdade adequada ao tipo da coluna."""
    if _is_boolean(series):
        return series.eq(_as_bool(value)).fillna(False).astype(bool)
    if pd.api.types.is_numeric_dtype(series.dtype):
        number = _as_number(value, label="de igualdade")
        return pd.to_numeric(series, errors="coerce").eq(number)
    # Texto/data: compara como string.
    return series.astype("string").eq(str(value)).fillna(False)


def _single_mask(series: pd.Series, op: str, value) -> pd.Series:
    """Máscara para operadores de comparação (eq/ne/gt/gte/lt/lte/contains)."""
    if op == "eq":
        return _eq_mask(series, value)
    if op == "ne":
        # Igualdade com três valores lógicos: nulos ficam de fora (como SQL).
        return series.notna() & ~_eq_mask(series, value)
    if op == "contains":
        return (
            series.astype("string")
            .str.contains(str(value), case=False, na=False, regex=False)
            .fillna(False)
        )

    numeric = pd.to_numeric(series, errors="coerce")
    number = _as_number(value, label=f"'{op}'")
    mask = {
        "gt": numeric > number,
        "gte": numeric >= number,
        "lt": numeric < number,
        "lte": numeric <= number,
    }[op]
    return mask.fillna(False)


def _filter_mask(df: pd.DataFrame, item: DatasetFilter) -> pd.Series:
    """Máscara booleana de um filtro individual."""
    series = _column(df, item.column)

    if item.op == "is_null":
        return series.isna()
    if item.op == "not_null":
        return series.notna()
    if item.op == "between":
        numeric = pd.to_numeric(series, errors="coerce")
        low = _as_number(item.min_value, label="'between' (mínimo)")
        high = _as_number(item.max_value, label="'between' (máximo)")
        return numeric.between(low, high).fillna(False)
    return _single_mask(series, item.op, item.value)


def apply_filters(df: pd.DataFrame, filters: Sequence[DatasetFilter]) -> pd.DataFrame:
    """Aplica todos os filtros da consulta (E lógico entre eles)."""
    result = df
    for item in filters:
        result = result[_filter_mask(result, item)]
    return result.copy()


def select_columns(df: pd.DataFrame, columns: Sequence[str] | None) -> pd.DataFrame:
    """Mantém apenas as colunas escolhidas, na ordem informada.

    `columns` vazio/None mantém a base inteira.
    """
    if not columns:
        return df
    for name in columns:
        _column(df, name)
    return df[list(columns)]


# Início de texto que planilhas interpretam como fórmula.
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _neutralize_formula(value):
    """Prefixa com apóstrofo textos que seriam executados ao abrir o CSV.

    As bases são compartilhadas entre usuários, então quem baixa não deve
    executar fórmulas escritas por quem enviou. Números ficam intactos.
    """
    if not isinstance(value, str) or not value.startswith(_FORMULA_PREFIXES):
        return value
    try:
        float(value.replace(",", "."))
        return value
    except ValueError:
        return "'" + value


def _safe_for_csv(df: pd.DataFrame) -> pd.DataFrame:
    safe = df.copy()
    for index in range(safe.shape[1]):
        column = safe.iloc[:, index]
        if column.dtype == object or isinstance(column.dtype, pd.StringDtype):
            safe.isetitem(index, column.map(_neutralize_formula, na_action="ignore"))
    safe.columns = [_neutralize_formula(name) for name in safe.columns]
    return safe


def build_export(df: pd.DataFrame, export_format: str) -> tuple[bytes, str]:
    """Gera o arquivo de exportação e devolve `(bytes, media_type)`.

    CSV sai com BOM (`utf-8-sig`) para o Excel abrir acentos corretamente.
    """
    if export_format == "csv":
        text = _safe_for_csv(df).to_csv(index=False)
        return text.encode("utf-8-sig"), "text/csv; charset=utf-8"
    if export_format == "xlsx":
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Sheet1")
            # Mantém o texto original, mas gravado como texto e não como fórmula.
            for row in writer.sheets["Sheet1"].iter_rows():
                for cell in row:
                    if cell.data_type == "f":
                        cell.data_type = "s"
        return (
            buffer.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    raise QueryError(
        f"Formato de exportação '{export_format}' não suportado. Use csv ou xlsx."
    )
