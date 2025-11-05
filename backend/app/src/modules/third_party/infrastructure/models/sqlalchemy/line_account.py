from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base, TimestampMixin


if TYPE_CHECKING:
    from .line_bot_account import ThirdPartyLineBotAccount
    from .line_bot import ThirdPartyLineBot
    from .user import ThirdPartyUser


class ThirdPartyLineAccount(Base, TimestampMixin):
    __tablename__ = "line_accounts"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    line_id: Mapped[str] = mapped_column(unique=True)
    remark: Mapped[str | None]

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    user: Mapped["ThirdPartyUser"] = relationship(back_populates="line_accounts")

    line_bot_links: Mapped[list["ThirdPartyLineBotAccount"]] = relationship(
        back_populates="line_account",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )

    @property
    def active_line_bots(self) -> list["ThirdPartyLineBot"]:
        return [link.line_bot for link in self.line_bot_links if link.active]
