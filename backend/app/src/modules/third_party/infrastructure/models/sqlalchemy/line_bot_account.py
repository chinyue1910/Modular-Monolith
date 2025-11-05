from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .line_bot import LineBot
    from .line_account import LineAccount


class LineBotAccount(Base):
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    line_bot_id: Mapped[UUID] = mapped_column(ForeignKey("line_bots.id", ondelete="CASCADE"))
    line_bot: Mapped["LineBot"] = relationship(back_populates="line_account_links")

    line_account_id: Mapped[UUID] = mapped_column(
        ForeignKey("line_accounts.id", ondelete="CASCADE")
    )
    line_account: Mapped["LineAccount"] = relationship(back_populates="line_bot_links")

    __local_table_args__ = (
        PrimaryKeyConstraint("line_bot_id", "line_account_id", name="uq_line_bot_account"),
    )
