from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from pgvector.sqlalchemy import Vector  # pyright: ignore[reportMissingTypeStubs]
from sqlalchemy import Enum, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

from ....domain.value_objects import AlertSeverity

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User
    from src.modules.work_order.infrastructure.models import WorkOrder

    from .alert_rule import AlertRule
    from .observed_value import ObservedValue


class AlertRecord(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(nullable=False)
    code: Mapped[str] = mapped_column(nullable=False)
    message: Mapped[str] = mapped_column(nullable=False)
    alert_severity: Mapped[AlertSeverity] = mapped_column(Enum(AlertSeverity), nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(nullable=True)
    acknowledged_message: Mapped[str | None] = mapped_column(nullable=True)
    search_vector: Mapped[list[float]] = mapped_column(Vector(768), nullable=False)

    alert_rule_id: Mapped[UUID] = mapped_column(ForeignKey("alert_rules.id"), nullable=False)
    alert_rule: Mapped["AlertRule"] = relationship(back_populates="alert_records")

    acknowledged_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    acknowledged_by: Mapped["User | None"] = relationship()

    work_orders: Mapped[list["WorkOrder"]] = relationship(
        cascade="all, delete-orphan", back_populates="alert_record"
    )

    observed_values: Mapped[list["ObservedValue"]] = relationship(cascade="all, delete-orphan")

    __table_args__: tuple[Index] = (
        Index(
            "idx_alert_record_search_vector",
            "search_vector",
            postgresql_using="hnsw",
            postgresql_ops={"search_vector": "vector_cosine_ops"},
        ),
    )
