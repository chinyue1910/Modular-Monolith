from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class AuthenticationRolePermission(Base):
    __tablename__ = "role_permissions"
    
    name: Mapped[str] = mapped_column(primary_key=True)

    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)