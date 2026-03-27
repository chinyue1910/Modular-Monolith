from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class AssetType(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)
