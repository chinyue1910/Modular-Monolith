from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import TimestampMixin

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .plant import Plant
    from .tag import Tag


class Gateway(Base, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    vendor: Mapped[str | None]
    description: Mapped[str | None]
    client_id: Mapped[str] = mapped_column(nullable=False)
    ip: Mapped[str] = mapped_column(nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    plant: Mapped["Plant"] = relationship(back_populates="gateways")

    tags: Mapped[list["Tag"]] = relationship(
        back_populates="gateway", single_parent=True, cascade="all, delete-orphan"
    )
