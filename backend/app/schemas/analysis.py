"""Schemas Pydantic das respostas do módulo de análise de datasets.

Spec 0007 — Dashboard de análise:
- `DatasetAnalysis` é o payload completo devolvido após analisar uma base
  (resumo, perfil por coluna, histogramas e preview das linhas).
"""

from pydantic import BaseModel, ConfigDict


class HistogramBin(BaseModel):
    """Faixa de um histograma de uma coluna numérica."""

    start: float
    end: float
    count: int


class ValueCount(BaseModel):
    """Valor mais frequente de uma coluna categórica/texto."""

    value: str
    count: int


class ColumnProfile(BaseModel):
    """Perfil estatístico de uma coluna do dataset."""

    name: str
    kind: str  # "number" | "text" | "boolean" | "datetime" | "unknown"
    non_null: int
    missing: int
    missing_pct: float
    unique: int
    # Estatísticas descritivas — apenas para colunas numéricas.
    mean: float | None = None
    std: float | None = None
    min: float | None = None
    max: float | None = None
    median: float | None = None
    # Valores mais frequentes — colunas não numéricas e numéricas discretas
    # (poucos valores inteiros distintos, ex.: 0/1).
    top_values: list[ValueCount] = []
    # Histograma com bordas redondas — apenas colunas numéricas contínuas.
    histogram: list[HistogramBin] = []


class DatasetAnalysis(BaseModel):
    """Análise completa de um dataset (upload ou base de demonstração)."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"source": "iris"}]})

    source: str  # "iris" | "upload"
    filename: str
    rows: int
    columns: int
    column_names: list[str]
    missing_cells: int
    missing_pct: float
    duplicate_rows: int
    profiles: list[ColumnProfile]
    preview: list[dict]
