from uuid import UUID
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from src.modules.iot_infra.infrastructure.models.sqlalchemy import Node

    from .inventory import Inventory
    from .inventory_record import InventoryRecord


class InventoryNode(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    remark: Mapped[str | None] = mapped_column(default=None, nullable=True)

    inventory_id: Mapped[UUID] = mapped_column(
        ForeignKey("inventories.id", ondelete="CASCADE"), unique=True
    )
    inventory: Mapped["Inventory"] = relationship(back_populates="inventory_nodes")

    node_id: Mapped[UUID] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"), unique=True)
    node: Mapped["Node"] = relationship(back_populates="inventories")

    inventory_records: Mapped[list["InventoryRecord"]] = relationship(
        back_populates="inventory_node"
    )
