from uuid import UUID

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class RolePlant(Base):
    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"))
    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))

    __local_table_args__ = (PrimaryKeyConstraint("role_id", "plant_id", name="uq_role_plant"),)
