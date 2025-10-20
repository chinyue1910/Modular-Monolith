from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class PlantLineBot(Base):
    plant_id: Mapped[int] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"))
    line_bot_id: Mapped[int] = mapped_column(ForeignKey("line_bots.id", ondelete="CASCADE"))

    __table_args__ = (PrimaryKeyConstraint("plant_id", "line_bot_id", name="uq_plant_line_bot"),)
