from uuid import UUID
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User

    from .inventory_node import InventoryNode
    from .inventory_record import InventoryRecord


class Inventory(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)

    stocktaker_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    stocktaker: Mapped["User"] = relationship()

    inventory_nodes: Mapped[list["InventoryNode"]] = relationship(back_populates="inventory")
    inventory_records: Mapped[list["InventoryRecord"]] = relationship(back_populates="inventory")
