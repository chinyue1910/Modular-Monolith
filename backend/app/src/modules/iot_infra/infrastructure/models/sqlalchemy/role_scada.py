from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class IotInfraRoleScada(Base):
    __tablename__ = "role_scadas"
    
    scada_id: Mapped[UUID] = mapped_column(ForeignKey("scadas.id", ondelete="CASCADE"), primary_key=True)
    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)
