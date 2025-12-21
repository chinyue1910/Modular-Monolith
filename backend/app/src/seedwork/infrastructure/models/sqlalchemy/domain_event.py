from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from ...database import Base, OperationMixin


class DomainEvent(Base, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    aggregate_id: Mapped[UUID] = mapped_column(nullable=False)
    aggregate_type: Mapped[str] = mapped_column(nullable=False)
    event_type: Mapped[str] = mapped_column(nullable=False)
    occurred_on: Mapped[datetime] = mapped_column(nullable=False)
    version: Mapped[int] = mapped_column(nullable=False)
    payload: Mapped[Any] = mapped_column(JSONB, nullable=False)

    __table_args__: tuple[UniqueConstraint] = (
        UniqueConstraint("aggregate_id", "version", name="uq_domain_event_aggregate_id_version"),
    )
