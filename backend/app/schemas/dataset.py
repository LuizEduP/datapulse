"""Schemas de datasets, consulta e exportação (Specs 0056/0057)."""

from datetime import datetime, timezone
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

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


MAX_TEXT_LENGTH = 5000


def _as_utc(value: datetime) -> datetime:
    """O SQLite devolve datas UTC sem fuso; marca o fuso para o navegador converter."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]


def _without_nul(value: Any) -> Any:
    """O PostgreSQL não guarda o caractere nulo em colunas de texto."""
    return value.replace("\x00", "") if isinstance(value, str) else value


NoNul = BeforeValidator(_without_nul)


class PublicUser(BaseModel):
    """O que um usuário vê sobre outro (sem e-mail)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    picture: str | None = None


class DatasetOut(BaseModel):
    """Metadados de um dataset persistido, para as listagens do dashboard."""

    id: int
    filename: str
    format: str
    source: str
    row_count: int
    column_count: int
    column_names: list[str]
    description: str
    owner: PublicUser | None  # None = base do sistema (Iris)
    is_owner: bool
    comment_count: int
    created_at: UtcDatetime


class DatasetUpdate(BaseModel):
    """Edição da análise escrita pelo dono da base."""

    description: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=MAX_TEXT_LENGTH), NoNul
    ]


class CommentCreate(BaseModel):
    body: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TEXT_LENGTH),
        NoNul,
    ]


class CommentOut(BaseModel):
    id: int
    body: str
    author: PublicUser
    can_delete: bool
    created_at: UtcDatetime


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

    name: Annotated[str, Field(min_length=1, max_length=100), NoNul]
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
