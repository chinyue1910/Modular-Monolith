from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

from ....domain.value_objects import InventoryRecordStatus

if TYPE_CHECKING:
    from src.modules.eam.infrastructure.models import Asset
    from src.modules.iot_infra.infrastructure.models import Node

    from .inventory import Inventory
    from .inventory_node import InventoryNode


class InventoryRecord(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    status: Mapped[InventoryRecordStatus] = mapped_column(
        Enum(InventoryRecordStatus), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(default=None, nullable=True)

    asset_id: Mapped[UUID | None] = mapped_column(ForeignKey("assets.id"), nullable=True)
    asset: Mapped["Asset | None"] = relationship(back_populates="inventory_records")

    material_id: Mapped[UUID | None] = mapped_column(ForeignKey("materials.id"), nullable=True)
    material: Mapped["Material | None"] = relationship(back_populates="inventory_records")

    node_id: Mapped[UUID] = mapped_column(ForeignKey("nodes.id"), nullable=False)
    node: Mapped["Node"] = relationship(back_populates="inventory_records")

    inventory_node_id: Mapped[UUID] = mapped_column(
        ForeignKey("inventory_nodes.id", ondelete="CASCADE"), nullable=False
    )
    inventory_node: Mapped["InventoryNode"] = relationship(back_populates="inventory_records")

    inventory_id: Mapped[UUID] = mapped_column(ForeignKey("inventories.id"), nullable=False)
    inventory: Mapped["Inventory"] = relationship(back_populates="inventory_records")
