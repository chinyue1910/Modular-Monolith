from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from pgvector.sqlalchemy import Vector  # pyright: ignore[reportMissingTypeStubs]
from sqlalchemy import Enum, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, OperationMixin, TimestampMixin

from ....domain.value_objects import WorkOrderStatus, WorkOrderType

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User
    from src.modules.iot_infra.infrastructure.models import Device
    from src.modules.alarm.infrastructure.models import AlertRecord

    from .maintenance_rule import MaintenanceRule
    from .work_order_picture import WorkOrderPicture


class WorkOrder(Base, OperationMixin, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    type: Mapped[WorkOrderType] = mapped_column(Enum(WorkOrderType), nullable=False)
    status: Mapped[WorkOrderStatus] = mapped_column(Enum(WorkOrderStatus), nullable=False)
    info: Mapped[str] = mapped_column(nullable=False)
    remark: Mapped[str | None] = mapped_column(nullable=True)
    dispatched_at: Mapped[datetime] = mapped_column(nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    expect_completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(nullable=True)
    cancelled_message: Mapped[str | None] = mapped_column(nullable=True)
    assignee: Mapped[str | None] = mapped_column(nullable=True)
    search_vector: Mapped[list[float]] = mapped_column(Vector(768), nullable=False)

    device_id: Mapped[UUID] = mapped_column(ForeignKey("devices.id"), nullable=False)
    device: Mapped["Device"] = relationship()

    alert_record_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("alert_records.id"), nullable=True
    )
    alert_record: Mapped["AlertRecord"] = relationship(back_populates="work_orders")

    maintenance_rule_id: Mapped[UUID] = mapped_column(
        ForeignKey("maintenance_rules.id"), nullable=False
    )
    maintenance_rule: Mapped["MaintenanceRule"] = relationship(back_populates="work_orders")

    pictures: Mapped[list["WorkOrderPicture"]] = relationship(cascade="all, delete-orphan")

    created_by: Mapped["User | None"] = relationship(foreign_keys="WorkOrder.created_by_id")

    __table_args__: tuple[Index] = (
        Index(
            "idx_work_order_search_vector",
            "search_vector",
            postgresql_using="hnsw",
            postgresql_ops={"search_vector": "vector_cosine_ops"},
        ),
    )
