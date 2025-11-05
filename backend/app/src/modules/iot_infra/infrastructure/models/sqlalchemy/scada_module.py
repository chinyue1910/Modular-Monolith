from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...database import IotInfraBase

if TYPE_CHECKING:
    from .scada_module_item import ScadaModuleItem


class ScadaModule(IotInfraBase):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    module_en_name: Mapped[str] = mapped_column(nullable=False, unique=True)
    module_zh_name: Mapped[str] = mapped_column(nullable=False, unique=True)

    scada_module_items: Mapped[list["ScadaModuleItem"]] = relationship(
        back_populates="scada_module",
        cascade="all, delete-orphan",
        single_parent=True,
        passive_deletes=True,
    )
