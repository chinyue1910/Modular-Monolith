from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin, SoftDeleteMixin, TimestampMixin

if TYPE_CHECKING:
    from src.modules.scada.infrastructure.models import Scada
    from src.modules.authentication.infrastructure.models import Role, Tenant

    from ......model.line_bot import LineBot
    from .gateway import Gateway
    from .node import Node
    from .tag import Tag


class Plant(Base, SoftDeleteMixin, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    plant_uid: Mapped[str] = mapped_column(unique=True, nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    country: Mapped[str | None]
    state: Mapped[str | None]
    city: Mapped[str | None]
    address: Mapped[str | None]
    longitude: Mapped[float | None]
    latitude: Mapped[float | None]
    remark: Mapped[str | None]

    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"))
    tenant: Mapped["Tenant"] = relationship(back_populates="plants")

    roles: Mapped[list["Role"]] = relationship(back_populates="plants", secondary="role_plants")
    nodes: Mapped[list["Node"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    scadas: Mapped[list["Scada"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    gateways: Mapped[list["Gateway"]] = relationship(
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    tags: Mapped[list["Tag"]] = relationship(
        back_populates="plant", primaryjoin="Tag.plant_uid == Plant.plant_uid"
    )
    line_bots: Mapped[list["LineBot"]] = relationship(
        back_populates="plants", secondary="plant_line_bots"
    )
