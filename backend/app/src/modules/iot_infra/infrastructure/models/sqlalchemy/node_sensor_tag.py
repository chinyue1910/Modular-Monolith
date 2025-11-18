from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class NodeSensorTag(Base):
    node_id: Mapped[UUID] = mapped_column(
        ForeignKey("nodes.id", ondelete="CASCADE"), primary_key=True
    )
    sensor_tag_id: Mapped[UUID] = mapped_column(
        ForeignKey("sensor_tags.id", ondelete="CASCADE"), primary_key=True
    )
