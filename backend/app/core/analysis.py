"""Análise exploratória de datasets com pandas.

Spec 0007 — Dashboard de análise:
- `analyze_dataframe` recebe um `DataFrame` e devolve um dicionário no formato
  de `DatasetAnalysis` (resumo, perfil por coluna e preview).
- `load_iris_dataset` carrega a base Iris embutida (`app/data/iris.csv`),
  usada pela rota `GET /analysis/iris` para ter algo visual sem upload.

Todas as colunas são convertidas para tipos JSON-safe (float/int/str/None)
antes de sair daqui, para o FastAPI serializar sem problemas.
"""

from pathlib import Path
from typing import Any
import math

import numpy as np
import pandas as pd

IRIS_CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "iris.csv"

# Quantidade de linhas enviadas na pré-visualização e de bins do histograma.
PREVIEW_ROWS = 10
HISTOGRAM_BINS = 10
TOP_VALUES = 8


def load_iris_dataset() -> pd.DataFrame:
    """Carrega a base Iris (150 linhas) embarcada no pacote da aplicação."""
    return pd.read_csv(IRIS_CSV_PATH)


def build_histogram(values: np.ndarray, bins: int = HISTOGRAM_BINS) -> list[dict]:
    """Calcula o histograma com bordas legíveis em vez de 10 faixas iguais.

    O `np.histogram` divide o intervalo bruto em partes iguais e gera bordas
    quebradas (ex.: 18, 22.7, 27.4…) mesmo para colunas inteiras como idade.
    Aqui as larguras saem de uma sequência "redonda" (1, 2, 5, 10, 20, 50…)
    e colunas inteiras recebem apenas larguras inteiras, de modo que cada
    faixa aparece na UI como algo como 10–20, 20–30… (idades) ou 4,0–4,5
    (medidas decimais).
    """
    vmin = float(np.min(values))
    vmax = float(np.max(values))
    span = vmax - vmin
    raw = span / bins if span > 0 else 1.0
    is_integer = bool(np.all(values == np.round(values)))

    if raw <= 0:
        raw = 1.0

    if is_integer:
        # Larguras inteiras: 1, 2, 5, 10, 20, 50… (mínimo 1 unidade).
        exp = max(0, math.floor(math.log10(raw)))
        base = float(10**exp)
        width = max(
            1.0,
            next(
                (mult * base for mult in (1, 2, 5, 10) if mult * base >= raw - 1e-9),
                base * 10,
            ),
        )
    else:
        # Larguras decimais "redondas": 1, 2, 2.5 ou 5 × 10^k.
        exp = math.floor(math.log10(raw))
        base = 10.0**exp
        width = next(
            (mult * base for mult in (1, 2, 2.5, 5, 10) if mult * base >= raw - 1e-9),
            base * 10,
        )

    # Primeira borda ≤ vmin alinhada à largura escolhida.
    start = math.floor(vmin / width) * width

    edges: list[float] = []
    edge = start
    while edge < vmax - 1e-9:
        edges.append(round(edge, 10))
        edge = round(edge + width, 10)
    # Última borda cobre vmax (último bin do numpy inclui a borda direita).
    edges.append(round(edge, 10))

    counts, _ = np.histogram(values, bins=edges)
    return [
        {
            "start": round(float(edges[i]), 4),
            "end": round(float(edges[i + 1]), 4),
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]


def _json_value(value: Any) -> Any:
    """Converte um valor do pandas em tipo serializável por JSON."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if pd.isna(value):
        return None
    if isinstance(value, (int, float, str, bool)):
        return value
    # numpy scalar / Timestamp etc.
    if hasattr(value, "item"):
        try:
            return _json_value(value.item())
        except (ValueError, AttributeError):
            pass
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return str(value)


def _column_kind(series: pd.Series) -> str:
    """Classifica a coluna em um 'kind' amigável para a UI."""
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "number"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    # Tenta interpretar textos como data antes de classificar como texto.
    # pandas 3: textos vêm como dtype `str`; pandas 2 usava `object`.
    if pd.api.types.is_string_dtype(series) or series.dtype == object:
        sample = series.dropna().head(20)
        if not sample.empty:
            try:
                parsed = pd.to_datetime(sample, errors="raise")
                if len(parsed) > 0:
                    return "datetime"
            except (ValueError, TypeError):
                pass
        return "text"
    return "unknown"


def _profile_column(name: str, series: pd.Series) -> dict:
    """Monta o perfil de uma coluna: nulos, únicos, stats e distribuição."""
    total = len(series)
    missing = int(series.isna().sum())
    non_null = total - missing
    kind = _column_kind(series)

    profile: dict[str, Any] = {
        "name": name,
        "kind": kind,
        "non_null": non_null,
        "missing": missing,
        "missing_pct": round(missing / total * 100, 2) if total else 0.0,
        "unique": int(series.nunique(dropna=True)),
    }

    if kind == "number":
        numeric = pd.to_numeric(series, errors="coerce").dropna()
        if not numeric.empty:
            profile.update(
                {
                    "mean": round(float(numeric.mean()), 4),
                    "std": round(float(numeric.std()), 4) if len(numeric) > 1 else 0.0,
                    "min": round(float(numeric.min()), 4),
                    "max": round(float(numeric.max()), 4),
                    "median": round(float(numeric.median()), 4),
                }
            )
            # Colunas inteiras com poucos valores distintos (ex.: 0/1 = não/sim)
            # viram barras de frequência por valor — faixas de histograma tipo
            # "0–1" não fazem sentido nesse caso.
            values = numeric.to_numpy()
            if numeric.nunique() > 1:
                is_discrete = (
                    numeric.nunique() <= TOP_VALUES
                    and bool(np.all(values == np.round(values)))
                )
                if is_discrete:
                    counts = numeric.value_counts().head(TOP_VALUES)
                    profile["top_values"] = [
                        {"value": str(int(value)), "count": int(count)}
                        for value, count in counts.items()
                    ]
                else:
                    profile["histogram"] = build_histogram(values)
    elif kind in ("text", "boolean", "datetime"):
        counts = series.dropna().astype(str).value_counts().head(TOP_VALUES)
        profile["top_values"] = [
            {"value": str(value), "count": int(count)} for value, count in counts.items()
        ]

    return profile


def analyze_dataframe(df: pd.DataFrame, *, source: str, filename: str) -> dict:
    """Executa a análise exploratória e devolve o payload de `DatasetAnalysis`."""
    # Normaliza nomes de colunas (strings) preservando a ordem original.
    df = df.copy()
    df.columns = [str(col) for col in df.columns]

    total_cells = int(df.shape[0] * df.shape[1])
    missing_cells = int(df.isna().sum().sum())

    preview_records = df.head(PREVIEW_ROWS).to_dict(orient="records")
    preview = [
        {str(key): _json_value(value) for key, value in record.items()}
        for record in preview_records
    ]

    return {
        "source": source,
        "filename": filename,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": list(df.columns),
        "missing_cells": missing_cells,
        "missing_pct": round(missing_cells / total_cells * 100, 2) if total_cells else 0.0,
        "duplicate_rows": int(df.duplicated().sum()),
        "profiles": [_profile_column(name, df[name]) for name in df.columns],
        "preview": preview,
    }
