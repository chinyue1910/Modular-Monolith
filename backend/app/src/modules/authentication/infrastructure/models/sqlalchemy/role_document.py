from uuid import UUID

from sqlalchemy import Enum, ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.modules.shared.domain.value_objects import DocumentType
from src.seedwork.infrastructure.database import Base


class RoleDocument(Base):
    documet_type: Mapped[DocumentType] = mapped_column(Enum(DocumentType), nullable=False)

    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"))

    __table_args__ = (PrimaryKeyConstraint("role_id", "documet_type", name="uq_role_document"),)
