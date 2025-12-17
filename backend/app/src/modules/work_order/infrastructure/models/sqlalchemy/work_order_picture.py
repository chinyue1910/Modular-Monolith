from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class WorkOrderPicture(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    work_order_id: Mapped[UUID | None] = mapped_column(ForeignKey("work_orders.id"), nullable=True)
