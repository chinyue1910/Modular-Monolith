from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import TimestampMixin

from ...database import ThirdPartyBase


if TYPE_CHECKING:
    from .line_bot_account import LineBotAccount
    from .line_bot import LineBot
    from .user import User


class LineAccount(ThirdPartyBase, TimestampMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    line_id: Mapped[str] = mapped_column(unique=True)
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
