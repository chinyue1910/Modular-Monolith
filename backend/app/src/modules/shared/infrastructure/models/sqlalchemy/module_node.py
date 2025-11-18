from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

if TYPE_CHECKING:
    from src.modules.iot_infra.infrastructure.models import Node


class ModuleNode(Base, TimestampMixin, OperationMixin):
    module: Mapped[str] = mapped_column(primary_key=True)

    node_id: Mapped[UUID] = mapped_column(
        ForeignKey("nodes.id", ondelete="CASCADE"), primary_key=True
    )
    node: Mapped["Node"] = relationship(lazy="joined")
