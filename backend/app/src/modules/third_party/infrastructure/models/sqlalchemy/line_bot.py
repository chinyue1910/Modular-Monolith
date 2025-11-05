from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.seedwork.infrastructure.database import Base, TimestampMixin, OperationMixin

from ....domain.value_object import RichMenuType

from .plant_line_bot import ThirdPartyPlantLineBot

if TYPE_CHECKING:
    from .line_account import ThirdPartyLineAccount
    from .line_bot_account import ThirdPartyLineBotAccount
    from .plant import ThirdPartyPlant
    from .rich_menu import ThirdPartyRichMenu


class ThirdPartyLineBot(Base, TimestampMixin, OperationMixin):
    __tablename__ = "line_bots"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    channel_id: Mapped[str] = mapped_column(unique=True, nullable=False)
    channel_name: Mapped[str] = mapped_column(nullable=False)
    channel_secret: Mapped[str] = mapped_column(nullable=False)
    channel_access_token: Mapped[str] = mapped_column(nullable=False)
    verified_at: Mapped[datetime | None]

    plants: Mapped[list["ThirdPartyPlant"]] = relationship(
        back_populates="line_bots", secondary=ThirdPartyPlantLineBot.__table__
    )
    line_account_links: Mapped[list["ThirdPartyLineBotAccount"]] = relationship(
        back_populates="line_bot",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    rich_menus: Mapped[list["ThirdPartyRichMenu"]] = relationship(
        back_populates="line_bot",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )

    @property
    def active_line_accounts(self) -> list["ThirdPartyLineAccount"]:
        return [link.line_account for link in self.line_account_links if link.active]

    @property
    def inactive_line_accounts(self) -> list["ThirdPartyLineAccount"]:
        return [link.line_account for link in self.line_account_links if not link.active]

    @property
    def rich_menu_default(self) -> "ThirdPartyRichMenu | None":
        return next(
            (
                rich_menu
                for rich_menu in self.rich_menus
                if rich_menu.rich_menu_type == RichMenuType.DEFAULT and rich_menu.image is not None
            ),
            None,
        )

    @property
    def rich_menu_member(self) -> "ThirdPartyRichMenu | None":
        return next(
            (
                rich_menu
                for rich_menu in self.rich_menus
                if rich_menu.rich_menu_type == RichMenuType.MEMBER and rich_menu.image is not None
            ),
            None,
        )
