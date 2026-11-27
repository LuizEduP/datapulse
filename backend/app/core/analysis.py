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
# Inteiros com intervalo até este tamanho ganham uma barra por valor.
MAX_UNIT_SPAN = 15
TOP_VALUES = 8
# Limites dos gráficos de relação (correlação e dispersão) e do boxplot.
# Quantas colunas numéricas ficam disponíveis para comparar (a tela mostra até 12).
MAX_RELATION_COLUMNS = 50
SCATTER_SAMPLE_ROWS = 500
MAX_OUTLIER_POINTS = 30
# Colunas que podem colorir os pontos: poucas categorias que se repetem.
MAX_CATEGORY_COLUMNS = 20
MAX_CATEGORY_VALUES = 50

# Datas escritas como 25/12/2025 ou 25-12-2025, com hora opcional.
_SLASH_DATE = r"\s*\d{1,2}[/-]\d{1,2}[/-]\d{4}(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?\s*"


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

    Inteiros num intervalo curto (notas 0–10, por exemplo) recebem uma barra por
    valor, com `start == end`: em faixas, a última juntaria os dois maiores.
    """
    vmin = float(np.min(values))
    vmax = float(np.max(values))
    span = vmax - vmin
    if not math.isfinite(span):
        return []
    raw = span / bins if span > 0 else 1.0
    # Números enormes com diferenças minúsculas (ex.: IDs longos): o float não
    # distingue faixas mais estreitas que alguns passos entre valores vizinhos.
    raw = max(raw, 4 * float(np.spacing(max(abs(vmin), abs(vmax)))))
    is_integer = bool(np.all(values == np.round(values)))

    # Acima de 2**53 o float não representa todos os inteiros.
    if is_integer and span <= MAX_UNIT_SPAN and max(abs(vmin), abs(vmax)) < 2**53:
        return [
            {"start": float(v), "end": float(v), "count": int(np.count_nonzero(values == v))}
            for v in range(int(vmin), int(vmax) + 1)
        ]

    if raw <= 0:
        raw = 1.0

    if is_integer:
        # Larguras inteiras: 1, 2, 5, 10, 20, 50… (mínimo 1 unidade).
        exp = max(0, math.floor(math.log10(raw)))
        base = float(10**exp)
        width = max(
            1.0,
            next(
                (mult * base for mult in (1, 2, 5, 10) if mult * base >= raw * (1 - 1e-9)),
                base * 10,
            ),
        )
    else:
        # Larguras decimais "redondas": 1, 2, 2.5 ou 5 × 10^k.
        exp = math.floor(math.log10(raw))
        base = 10.0**exp
        width = next(
            (mult * base for mult in (1, 2, 2.5, 5, 10) if mult * base >= raw * (1 - 1e-9)),
            base * 10,
        )

    # Primeira borda ≤ vmin alinhada à largura escolhida.
    start = math.floor(vmin / width) * width
    # A quantidade de faixas é calculada (e não somada num laço) para nunca travar.
    count = max(1, math.ceil((vmax - start) / width - 1e-9))
    # Casas conforme a largura, para valores como 1e-12 não virarem zero.
    decimals = max(0, 2 - math.floor(math.log10(width)))
    edges = [round(start + index * width, decimals) for index in range(count + 1)]
    # As pontas sempre cobrem os dados (o último bin inclui a borda direita).
    edges[0] = min(edges[0], vmin)
    edges[-1] = max(edges[-1], vmax)
    edges = np.unique(edges)

    counts, _ = np.histogram(values, bins=edges)
    return [
        {"start": float(edges[i]), "end": float(edges[i + 1]), "count": int(counts[i])}
        for i in range(len(counts))
    ]


def _precise(value: float) -> float:
    """Corta o ruído do float sem zerar valores muito pequenos."""
    return float(f"{value:.12g}")


def _stat(value: float) -> float | None:
    """Estatística pronta para JSON: None quando estoura o limite do float."""
    value = float(value)
    if not math.isfinite(value):
        return None
    if value and abs(value) < 0.01:
        return float(f"{value:.4g}")
    return round(value, 4)


def _json_value(value: Any) -> Any:
    """Converte um valor do pandas em tipo serializável por JSON."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, float) and math.isinf(value):
        return str(value)  # JSON não tem infinito: vai como "inf" / "-inf"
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


def _is_slash_date(values: pd.Series) -> bool | None:
    """Valida datas com barra (dia/mês primeiro, depois mês/dia).

    Devolve `None` quando o texto não tem esse formato.
    """
    if pd.api.types.infer_dtype(values, skipna=True) != "string":
        return None
    if not values.str.fullmatch(_SLASH_DATE).all():
        return None
    days = values.str.strip().str.split().str[0].str.replace("-", "/", regex=False)
    return any(
        bool(pd.to_datetime(days, format=fmt, errors="coerce").notna().all())
        for fmt in ("%d/%m/%Y", "%m/%d/%Y")
    )


def _column_kind(series: pd.Series) -> str:
    """Classifica a coluna em um 'kind' amigável para a UI."""
    if (
        pd.api.types.is_bool_dtype(series)
        # Booleanos com células vazias chegam como `object`.
        or pd.api.types.infer_dtype(series, skipna=True) == "boolean"
    ):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "number"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    # Tenta interpretar textos como data antes de classificar como texto.
    # pandas 3: textos vêm como dtype `str`; pandas 2 usava `object`.
    if pd.api.types.is_string_dtype(series) or series.dtype == object:
        values = series.dropna()
        if not values.empty:
            slash_date = _is_slash_date(values)
            if slash_date is not None:
                return "datetime" if slash_date else "text"
        sample = values.head(20)
        if not sample.empty:
            try:
                parsed = pd.to_datetime(sample, errors="raise")
                if len(parsed) > 0:
                    return "datetime"
            except (ValueError, TypeError):
                pass
        return "text"
    return "unknown"


def _finite_numbers(series: pd.Series) -> pd.Series:
    """Coluna como float, com texto e infinitos virando vazio."""
    numbers = pd.to_numeric(series, errors="coerce").astype("float64")
    return numbers.where(np.isfinite(numbers))


def build_box(values: np.ndarray) -> dict:
    """Quartis, limites (1,5 × intervalo interquartil) e valores atípicos."""
    q1, median, q3 = (float(v) for v in np.percentile(values, [25, 50, 75]))
    reach = 1.5 * (q3 - q1)
    is_outlier = (values < q1 - reach) | (values > q3 + reach)
    inside = values[~is_outlier]
    outliers = np.sort(values[is_outlier])
    shown = outliers
    if len(outliers) > MAX_OUTLIER_POINTS:
        # Espalha a amostra para manter os dois extremos.
        picks = np.linspace(0, len(outliers) - 1, MAX_OUTLIER_POINTS).round().astype(int)
        shown = outliers[picks]
    low = min(float(inside.min()), q1) if len(inside) else q1
    high = max(float(inside.max()), q3) if len(inside) else q3
    return {
        "q1": _precise(q1),
        "median": _precise(median),
        "q3": _precise(q3),
        "whisker_low": _precise(low),
        "whisker_high": _precise(high),
        "outlier_count": int(len(outliers)),
        "outlier_values": [_precise(v) for v in shown],
    }


def _category_label(value: Any, kind: str) -> str:
    if kind == "boolean":
        return "Verdadeiro" if value else "Falso"
    if kind == "number":
        return str(int(value))
    return str(value)


def build_categories(df: pd.DataFrame, profiles: list[dict], rows: np.ndarray) -> list[dict]:
    """Categoria de cada linha amostrada, para colorir os gráficos.

    `values` vem da mais frequente para a menos frequente (na base inteira) e
    `codes` aponta, linha a linha, para a posição em `values` (None = vazio).
    """
    result: list[dict] = []
    for profile in profiles:
        kind = profile["kind"]
        # Numérica só entra quando é discreta (poucos inteiros, ex.: 0/1).
        discrete = kind == "number" and bool(profile.get("top_values"))
        if not (discrete or kind in ("text", "boolean")):
            continue
        # Valores que quase não se repetem são identificadores, não categorias.
        limit = min(MAX_CATEGORY_VALUES, profile["non_null"] // 2)
        if not 2 <= profile["unique"] <= limit:
            continue

        series = df[profile["name"]]
        # Converte só os valores distintos (no máximo 50), não cada linha.
        names = {value: _category_label(value, kind) for value in series.dropna().unique()}
        labels = series.map(names)
        counts = labels.value_counts().to_dict()
        values = sorted(counts, key=lambda label: (-counts[label], label))
        codes = {label: index for index, label in enumerate(values)}
        result.append(
            {
                "name": profile["name"],
                "values": values,
                "codes": [codes.get(label) for label in labels.iloc[rows]],
            }
        )
        if len(result) == MAX_CATEGORY_COLUMNS:
            break
    return result


def build_relations(df: pd.DataFrame, profiles: list[dict]) -> tuple[dict | None, dict | None]:
    """Matriz de correlação (Pearson) e amostra de pontos das colunas numéricas."""
    candidates = [
        profile["name"]
        for profile in profiles
        if profile["kind"] == "number" and profile["unique"] > 1
    ]
    if len(candidates) < 2:
        return None, None

    names = candidates[:MAX_RELATION_COLUMNS]
    numbers = pd.DataFrame({name: _finite_numbers(df[name]) for name in names})
    matrix = numbers.corr().to_numpy()
    correlation = {
        "columns": names,
        "matrix": [[None if np.isnan(v) else round(float(v), 3) for v in row] for row in matrix],
        "total_columns": len(candidates),
    }

    sample = numbers
    if len(numbers) > SCATTER_SAMPLE_ROWS:
        sample = numbers.sample(SCATTER_SAMPLE_ROWS, random_state=0).sort_index()
    scatter = {
        "columns": names,
        "rows": [
            [None if np.isnan(v) else _precise(v) for v in row]
            for row in sample.to_numpy()
        ],
        "total_rows": int(len(numbers)),
        "categories": build_categories(df, profiles, sample.index.to_numpy()),
    }
    return correlation, scatter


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
        # Infinitos ficam fora das estatísticas e dos gráficos.
        numeric = _finite_numbers(series).dropna()
        if not numeric.empty:
            profile.update(
                {
                    "mean": _stat(numeric.mean()),
                    "std": _stat(numeric.std()) if len(numeric) > 1 else 0.0,
                    "min": _stat(numeric.min()),
                    "max": _stat(numeric.max()),
                    "median": _stat(numeric.median()),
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
                    profile["box"] = build_box(values)
    elif kind in ("text", "boolean", "datetime"):
        values = series.dropna().astype(str)
        if kind == "boolean":
            values = values.replace({"True": "Verdadeiro", "False": "Falso"})
        counts = values.value_counts().head(TOP_VALUES)
        profile["top_values"] = [
            {"value": str(value), "count": int(count)} for value, count in counts.items()
        ]

    return profile


def analyze_dataframe(df: pd.DataFrame, *, source: str, filename: str) -> dict:
    """Executa a análise exploratória e devolve o payload de `DatasetAnalysis`."""
    # Normaliza nomes de colunas (strings) preservando a ordem original.
    # O índice vira 0..n-1, então rótulo e posição da linha coincidem na amostra.
    df = df.reset_index(drop=True)
    df.columns = [str(col) for col in df.columns]

    total_cells = int(df.shape[0] * df.shape[1])
    missing_cells = int(df.isna().sum().sum())

    preview_records = df.head(PREVIEW_ROWS).to_dict(orient="records")
    preview = [
        {str(key): _json_value(value) for key, value in record.items()}
        for record in preview_records
    ]

    profiles = [_profile_column(name, df[name]) for name in df.columns]
    correlation, scatter = build_relations(df, profiles)

    return {
        "source": source,
        "filename": filename,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": list(df.columns),
        "missing_cells": missing_cells,
        "missing_pct": round(missing_cells / total_cells * 100, 2) if total_cells else 0.0,
        "duplicate_rows": int(df.duplicated().sum()),
        "profiles": profiles,
        "preview": preview,
        "correlation": correlation,
        "scatter": scatter,
    }
