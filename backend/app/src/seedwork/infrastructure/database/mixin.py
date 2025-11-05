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


class OperationMixin:
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    updated_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))