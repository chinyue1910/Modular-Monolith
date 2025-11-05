from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .scada_module import IotInfraScadaModule


class IotInfraScadaModuleItem(Base):
    __tablename__ = "scada_module_items"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    item_en_name: Mapped[str] = mapped_column(nullable=False)
    item_zh_name: Mapped[str] = mapped_column(nullable=False)
    image_name: Mapped[str] = mapped_column(nullable=False)

    scada_module_id: Mapped[UUID] = mapped_column(ForeignKey("scada_modules.id", ondelete="CASCADE"))
    scada_module: Mapped["IotInfraScadaModule"] = relationship(back_populates="scada_module_items")
