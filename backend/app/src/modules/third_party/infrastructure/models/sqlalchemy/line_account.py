from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.seedwork.infrastructure.database import Base, TimestampMixin

if TYPE_CHECKING:
    from src.modules.identity.infrastructure.models import User

    from .line_bot import LineBot
    from .line_bot_account import LineBotAccount


class LineAccount(Base, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    line_id: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)
    remark: Mapped[str | None]

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    user: Mapped["User"] = relationship(back_populates="line_accounts")

    line_bot_links: Mapped[list["LineBotAccount"]] = relationship(
        back_populates="line_account",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )

    @property
    def active_line_bots(self) -> list["LineBot"]:
        return [link.line_bot for link in self.line_bot_links if link.active]
