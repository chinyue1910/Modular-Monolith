from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.seedwork.infrastructure.database import OperationMixin, TimestampMixin

from ....domain.value_object import RichMenuType
from ...database import ThirdPartyBase
from .plant_line_bot import PlantLineBot

if TYPE_CHECKING:
    from .line_account import LineAccount
    from .line_bot_account import LineBotAccount
    from .plant import Plant
    from .rich_menu import RichMenu


class LineBot(ThirdPartyBase, TimestampMixin, OperationMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    channel_id: Mapped[str] = mapped_column(unique=True, nullable=False)
    channel_name: Mapped[str] = mapped_column(nullable=False)
    channel_secret: Mapped[str] = mapped_column(nullable=False)
    channel_access_token: Mapped[str] = mapped_column(nullable=False)
    verified_at: Mapped[datetime | None]

    plants: Mapped[list["Plant"]] = relationship(
        back_populates="line_bots", secondary=PlantLineBot.__table__
    )
    line_account_links: Mapped[list["LineBotAccount"]] = relationship(
        back_populates="line_bot",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    rich_menus: Mapped[list["RichMenu"]] = relationship(
        back_populates="line_bot",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )

    @property
    def active_line_accounts(self) -> list["LineAccount"]:
        return [link.line_account for link in self.line_account_links if link.active]

    @property
    def inactive_line_accounts(self) -> list["LineAccount"]:
        return [link.line_account for link in self.line_account_links if not link.active]

    @property
    def rich_menu_default(self) -> "RichMenu | None":
        return next(
            (
                rich_menu
                for rich_menu in self.rich_menus
                if rich_menu.rich_menu_type == RichMenuType.DEFAULT and rich_menu.image is not None
            ),
            None,
        )

    @property
    def rich_menu_member(self) -> "RichMenu | None":
        return next(
            (
                rich_menu
                for rich_menu in self.rich_menus
                if rich_menu.rich_menu_type == RichMenuType.MEMBER and rich_menu.image is not None
            ),
            None,
        )
