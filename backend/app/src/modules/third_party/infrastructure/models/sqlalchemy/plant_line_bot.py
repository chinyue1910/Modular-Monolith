from uuid import UUID

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column
from src.seedwork.infrastructure.database import Base


class PlantLineBot(Base):
    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    line_bot_id: Mapped[UUID] = mapped_column(ForeignKey("line_bots.id", ondelete="CASCADE"))

    __local_table_args__ = (
        PrimaryKeyConstraint("plant_id", "line_bot_id", name="uq_plant_line_bot"),
    )
