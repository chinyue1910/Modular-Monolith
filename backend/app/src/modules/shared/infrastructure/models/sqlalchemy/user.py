from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class User(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(unique=True, nullable=False)
    email: Mapped[str] = mapped_column(nullable=False)

    __table_args__ = {"extend_existing": True}
