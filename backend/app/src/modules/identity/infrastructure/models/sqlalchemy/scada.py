from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...database import IdentityBase
from .role_scada import RoleScada

if TYPE_CHECKING:
    from .plant import Plant
    from .role import Role


class Scada(IdentityBase):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)

    roles: Mapped[list["Role"]] = relationship(
        back_populates="scadas", secondary=RoleScada.__table__, passive_deletes=True
    )

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="scadas")
