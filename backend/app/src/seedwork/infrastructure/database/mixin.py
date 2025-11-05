from datetime import datetime
from typing import Generic, TypeVar, cast
from uuid import UUID

from sqlalchemy import Column, ForeignKey, func
from sqlalchemy.orm import Mapped, declared_attr, mapped_column, relationship

from .base import Base

TModel = TypeVar("TModel", bound=Base)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(default=func.now(), onupdate=func.now())


class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None]


class OperationMixin(Generic[TModel]):
    user_model: type[TModel]

    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    updated_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    @declared_attr
    def created_by(cls) -> Mapped["TModel | None"]:
        return relationship(
            "user_model",
            foreign_keys=lambda: [cast(Column, cls.created_by_id)],
            remote_side="user_model.id",
        )

    @declared_attr
    def updated_by(cls) -> Mapped["TModel | None"]:
        return relationship(
            "user_model",
            foreign_keys=lambda: [cast(Column, cls.updated_by_id)],
            remote_side="user_model.id",
        )

    @property
    def creator(self) -> str | None:
        return getattr(self.created_by, "name") if self.created_by else None

    @property
    def modifier(self) -> str | None:
        return getattr(self.updated_by, "name") if self.updated_by else None
