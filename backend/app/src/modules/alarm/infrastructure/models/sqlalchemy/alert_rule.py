from typing import TYPE_CHECKING
from uuid import UUID

from pgvector.sqlalchemy import Vector  # pyright: ignore[reportMissingTypeStubs]
from sqlalchemy import Enum, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, SoftDeleteMixin

from ....domain.value_objects import AlertSeverity, ConditionStrategy

if TYPE_CHECKING:
    from src.modules.iot_infra.infrastructure.models import Plant
    from .condition import Condition
    from .alert_record import AlertRecord


class AlertRule(Base, SoftDeleteMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)
    code: Mapped[str] = mapped_column(nullable=False)
    message: Mapped[str] = mapped_column(nullable=False)
    alert_severity: Mapped[AlertSeverity] = mapped_column(Enum(AlertSeverity), nullable=False)
    active: Mapped[bool] = mapped_column(nullable=False)
    auto_create_work_order: Mapped[bool] = mapped_column(nullable=False)
    condition_strategy: Mapped[ConditionStrategy] = mapped_column(
        Enum(ConditionStrategy), nullable=False
    )
    required_consecutive_occurrences: Mapped[int] = mapped_column(nullable=False)
    delay_between_notifications: Mapped[int] = mapped_column(nullable=False)
    search_vector: Mapped[list[float]] = mapped_column(Vector(768), nullable=False)

    plant_id: Mapped[UUID] = mapped_column(ForeignKey("plants.id"), nullable=False)
    plant: Mapped["Plant"] = relationship(back_populates="alert_rules")

    conditions: Mapped[list["Condition"]] = relationship(cascade="all, delete-orphan")
    alert_records: Mapped[list["AlertRecord"]] = relationship(cascade="all, delete-orphan")

    __table_args__: tuple[Index] = (
        Index(
            "idx_alert_rule_search_vector",
            "search_vector",
            postgresql_using="hnsw",
            postgresql_ops={"search_vector": "vector_cosine_ops"},
        ),
    )
