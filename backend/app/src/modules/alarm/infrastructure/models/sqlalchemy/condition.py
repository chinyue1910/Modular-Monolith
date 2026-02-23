from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

from ....domain.value_objects import EvaluationType

if TYPE_CHECKING:
    from src.modules.iot_infra.infrastructure.models import SensorTag

    from .alert_rule import AlertRule


class Condition(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    evaluation_type: Mapped[EvaluationType] = mapped_column(Enum(EvaluationType), nullable=False)
    operator: Mapped[str] = mapped_column(nullable=False)
    value: Mapped[float] = mapped_column(nullable=False)
    percentage: Mapped[float] = mapped_column(default=0, nullable=False)
    offset: Mapped[int | None] = mapped_column(default=None, nullable=True)

    alert_rule_id: Mapped[UUID] = mapped_column(ForeignKey("alert_rules.id"), nullable=False)
    alert_rule: Mapped["AlertRule"] = relationship(back_populates="conditions")

    sensor_tag_id: Mapped[UUID] = mapped_column(ForeignKey("sensor_tags.id"), nullable=False)
    sensor_tag: Mapped["SensorTag"] = relationship()
