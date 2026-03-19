from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

from ....domain.value_objects import DocumentStatus

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User


class Document(Base, OperationMixin, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    size: Mapped[int | None] = mapped_column(nullable=True, default=None)
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus), default=DocumentStatus.pending, nullable=False
    )
    reason: Mapped[str | None] = mapped_column(nullable=True, default=None)

    created_by: Mapped["User | None"] = relationship(foreign_keys="Document.created_by_id")

    @property
    def creator(self) -> str | None:
        return self.created_by.name if self.created_by else None
