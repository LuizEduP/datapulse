"""Schemas de datasets, consulta e exportação (Specs 0056/0057)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.analysis import DatasetAnalysis

# Operadores de filtro aceitos na consulta/exportação.
FilterOp = Literal[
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
]

ExportFormat = Literal["csv", "xlsx"]

# Operadores que não recebem valor (verificam presença/ausência de nulo).
NULLARY_OPS = {"is_null", "not_null"}


class DatasetFilter(BaseModel):
    """Um filtro da consulta: coluna + operador + valor (ou intervalo)."""

    column: str = Field(min_length=1)
    op: FilterOp
    # Valor único para eq/ne/contains/gt/gte/lt/lte.
    value: str | float | int | bool | None = None
    # Intervalo para between.
    min_value: float | None = None
    max_value: float | None = None

    @model_validator(mode="after")
    def _check_arguments(self) -> "DatasetFilter":
        """Cada operador exige os argumentos que ele usa (e só eles)."""
        if self.op in NULLARY_OPS:
            return self
        if self.op == "between":
            if self.min_value is None or self.max_value is None:
                raise ValueError("O filtro 'between' precisa de min_value e max_value.")
            return self
        if self.value is None:
            raise ValueError(f"O filtro '{self.op}' precisa de um valor.")
        return self


class DatasetOut(BaseModel):
    """Metadados de um dataset persistido, para a listagem do dashboard."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    format: str
    source: str
    row_count: int
    column_count: int
    column_names: list[str]
    created_at: datetime


class DatasetCreated(BaseModel):
    """Resposta do upload: metadados + análise completa pronta para a UI."""

    dataset: DatasetOut
    analysis: DatasetAnalysis


class DatasetQueryRequest(BaseModel):
    """Consulta reutilizada pelo preview e pela exportação."""

    columns: list[str] | None = None
    filters: list[DatasetFilter] = Field(default_factory=list)


class DatasetQueryResponse(BaseModel):
    """Resultado da consulta (amostra) com o total de linhas filtradas."""

    columns: list[str]
    rows: list[dict[str, Any]]
    total_rows: int
    truncated: bool


class DatasetExportRequest(DatasetQueryRequest):
    """Consulta + formato para gerar o arquivo de download."""

    format: ExportFormat = "csv"


class ExportPresetCreate(BaseModel):
    """Payload para salvar um preset de exportação (Spec 0057)."""

    name: str = Field(min_length=1, max_length=100)
    columns: list[str] | None = None
    filters: list[DatasetFilter] = Field(default_factory=list)
    format: ExportFormat = "csv"


class ExportPresetOut(BaseModel):
    """Preset salvo, pronto para recarregar na modal de exportação."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    columns: list[str] | None
    filters: list[DatasetFilter]
    format: str
    created_at: datetime
