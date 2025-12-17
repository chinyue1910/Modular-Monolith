from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .maintain_rule import MaintainRule


class WorkOrderInstantCache(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    recurrence_at: Mapped[datetime] = mapped_column(nullable=False)
    dispatch_at: Mapped[datetime] = mapped_column(nullable=False)
    device_id: Mapped[UUID] = mapped_column(ForeignKey("devices.id"), nullable=False)
    info: Mapped[str] = mapped_column(nullable=False)
    remark: Mapped[str | None] = mapped_column()

    maintain_rule_id: Mapped[UUID] = mapped_column(ForeignKey("maintain_rules.id"), nullable=False)
    maintain_rule: Mapped["MaintainRule"] = relationship(back_populates="instant_caches")
