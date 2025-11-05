from datetime import datetime
from typing import TypeVar, Any
from uuid import UUID

from sqlalchemy import ForeignKey, func
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from .base import Base

TModel = TypeVar("TModel", bound=Base)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(default=func.now(), onupdate=func.now())


class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None]


class OperationMixin:
    @declared_attr.directive
    def created_by_id(cls: Any) -> Mapped[UUID | None]:
        schema = cls.metadata.schema or None
        target = f"{schema + '.' if schema else ''}users.id"
        return mapped_column(ForeignKey(target, ondelete="SET NULL"))

    @declared_attr.directive
    def updated_by_id(cls: Any) -> Mapped[UUID | None]:
        schema = cls.metadata.schema or None
        target = f"{schema + '.' if schema else ''}users.id"
        return mapped_column(ForeignKey(target, ondelete="SET NULL"))