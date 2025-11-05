from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.seedwork.infrastructure.database import Base

if TYPE_CHECKING:
    from .line_bot import ThirdPartyLineBot
    from .line_account import ThirdPartyLineAccount


class ThirdPartyLineBotAccount(Base):
    __tablename__ = "line_bot_accounts"
    
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    line_bot_id: Mapped[UUID] = mapped_column(
        ForeignKey("line_bots.id", ondelete="CASCADE"), primary_key=True
    )
    line_bot: Mapped["ThirdPartyLineBot"] = relationship(back_populates="line_account_links")

    line_account_id: Mapped[UUID] = mapped_column(
        ForeignKey("line_accounts.id", ondelete="CASCADE"), primary_key=True
    )
    line_account: Mapped["ThirdPartyLineAccount"] = relationship(back_populates="line_bot_links")
