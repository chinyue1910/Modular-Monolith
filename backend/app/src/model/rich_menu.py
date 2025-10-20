from src.database import Base, TimestampMixin, SoftDeleteMixin
from sqlalchemy import JSON, ForeignKey, Enum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Any, TYPE_CHECKING
from enum import IntEnum, StrEnum
from linebot.v3.messaging.models import RichMenuRequest

if TYPE_CHECKING:
    from src.model import LineBot


class RichMenuType(IntEnum):
    DEFAULT = 1
    MEMBER = 2


class RichMenuTypeMapper(StrEnum):
    DEFAULT = "default"
    MEMBER = "member"


class RichMenu(Base, TimestampMixin, SoftDeleteMixin):
    id: Mapped[int] = mapped_column(primary_key=True)
    rich_menu_id: Mapped[str] = mapped_column(unique=True, nullable=False)
    rich_menu_setting: Mapped[Any] = mapped_column(JSON, nullable=False)
    image: Mapped[str | None]
    rich_menu_type: Mapped[RichMenuType] = mapped_column(Enum(RichMenuType), nullable=False)

    line_bot_id: Mapped[int] = mapped_column(ForeignKey("line_bots.id", ondelete="CASCADE"))
    line_bot: Mapped["LineBot"] = relationship(back_populates="rich_menus")

    __table_args__ = (
        UniqueConstraint(
            "line_bot_id", "rich_menu_type", "deleted_at", name="uq_line_bot_rich_menu_type"
        ),
        UniqueConstraint(
            "line_bot_id", "rich_menu_type", "image", name="uq_line_bot_rich_menu_type_image"
        ),
    )

    @property
    def name(self) -> str:
        return RichMenuRequest.from_json(self.rich_menu_setting).name
