from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class PlantLineBot(Base):
    plant_id: Mapped[UUID] = mapped_column(
        ForeignKey("plants.id", ondelete="CASCADE"), primary_key=True
    )
    line_bot_id: Mapped[UUID] = mapped_column(
        ForeignKey("line_bots.id", ondelete="CASCADE"), primary_key=True
    )
