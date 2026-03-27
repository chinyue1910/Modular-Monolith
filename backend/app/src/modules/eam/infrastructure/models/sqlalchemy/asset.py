from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, SoftDeleteMixin

from ....domain.value_objects import AssetStatus

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models.sqlalchemy import User
    from src.modules.inventory.infrastructure.models.sqlalchemy import InventoryRecord
    from src.modules.iot_infra.infrastructure.models.sqlalchemy import Node

    from .asset_picture import AssetPicture
    from .asset_type import AssetType


class Asset(Base, SoftDeleteMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True, nullable=False)
    status: Mapped[AssetStatus] = mapped_column(Enum(AssetStatus), nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    vendor: Mapped[str | None] = mapped_column(default=None, nullable=True)
    model: Mapped[str | None] = mapped_column(default=None, nullable=True)
    serial_number: Mapped[str | None] = mapped_column(default=None, nullable=True)
    manufactured_date: Mapped[date | None] = mapped_column(default=None, nullable=True)
    purchase_date: Mapped[date | None] = mapped_column(default=None, nullable=True)
    purchase_price: Mapped[float | None] = mapped_column(default=None, nullable=True)
    useful_life: Mapped[int] = mapped_column(nullable=False)
    longitude: Mapped[float | None] = mapped_column(default=None, nullable=True)
    latitude: Mapped[float | None] = mapped_column(default=None, nullable=True)
    remark: Mapped[str | None] = mapped_column(default=None, nullable=True)

    asset_type_id: Mapped[UUID] = mapped_column(ForeignKey("asset_types.id"), nullable=False)
    asset_type: Mapped["AssetType"] = relationship()

    custodian_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    custodian: Mapped["User"] = relationship()

    depository_id: Mapped[UUID] = mapped_column(ForeignKey("nodes.id"), nullable=False)
    depository: Mapped["Node"] = relationship()

    pictures: Mapped[list["AssetPicture"]] = relationship(back_populates="asset")

    inventory_records: Mapped[list["InventoryRecord"]] = relationship(back_populates="asset")
