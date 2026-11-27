"""Modelos de datasets persistidos e presets de exportação (Specs 0056/0057)."""

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, LargeBinary, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import User


class Dataset(Base):
    """Planilha enviada pelo usuário, persistida para consulta/exportação.

    Spec 0056 — persistência: o arquivo original fica no banco (SQLite local;
    em produção pode migrar para object storage sem mudar a API).
    """

    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    # Extensão/formato original: "csv" ou "xlsx".
    format: Mapped[str] = mapped_column(String(10), nullable=False)
    # Origem: "upload" (arquivo do usuário) ou "iris" (base demo).
    source: Mapped[str] = mapped_column(String(10), nullable=False, default="upload")
    content: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    # Resumo salvo no momento do upload para listagem sem reprocessar o arquivo.
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False)
    column_names: Mapped[list] = mapped_column(JSON, nullable=False)
    # Spec 0059: quem enviou (vazio = base do sistema, como a Iris) e a análise escrita.
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), index=True, nullable=True
    )
    description: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Presets de exportação da base (apagados junto com o dataset em código;
    # o SQLite não habilita FK cascade por padrão).
    presets: Mapped[list["ExportPreset"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    comments: Mapped[list["DatasetComment"]] = relationship(cascade="all, delete-orphan")
    owner: Mapped["User"] = relationship("User")


class ExportPreset(Base):
    """Configuração de exportação salva pelo usuário (Spec 0057).

    Guarda colunas + filtros + formato para repetir a mesma consulta
    sem reconfigurar a modal de exportação.
    """

    __tablename__ = "export_presets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    # Cada usuário vê apenas os próprios presets.
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Lista de nomes de colunas (None = todas) e lista de filtros serializados.
    # Anotação sem union: SQLAlchemy 2.0.36 não suporta `list | None` no
    # Python 3.14; a nulabilidade vive no `nullable=True`.
    columns: Mapped[list] = mapped_column(JSON, nullable=True)
    filters: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    format: Mapped[str] = mapped_column(String(10), nullable=False, default="csv")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    dataset: Mapped[Dataset] = relationship(back_populates="presets")


class DatasetComment(Base):
    """Comentário/análise de um usuário logado sobre uma base (Spec 0059)."""

    __tablename__ = "dataset_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    author: Mapped["User"] = relationship("User")
