from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from linebot.v3.messaging.models import RichMenuRequest  # pyright: ignore[reportMissingTypeStubs]
from sqlalchemy import Enum, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.seedwork.infrastructure.database import Base, SoftDeleteMixin, TimestampMixin

from ....domain.value_object import RichMenuType

if TYPE_CHECKING:
    from .line_bot import LineBot


class RichMenu(Base, TimestampMixin, SoftDeleteMixin):
    id: Mapped[UUID] = mapped_column(primary_key=True)
    rich_menu_id: Mapped[str] = mapped_column(unique=True, nullable=False)
    rich_menu_setting: Mapped[Any] = mapped_column(JSONB, nullable=False)
    image: Mapped[str | None] = mapped_column(nullable=True)
    rich_menu_type: Mapped[RichMenuType | None] = mapped_column(Enum(RichMenuType))

    line_bot_id: Mapped[UUID] = mapped_column(ForeignKey("line_bots.id", ondelete="CASCADE"))
    line_bot: Mapped["LineBot"] = relationship(back_populates="rich_menus")

    __table_args__: tuple[UniqueConstraint, UniqueConstraint] = (
        UniqueConstraint(
            "line_bot_id", "rich_menu_type", "deleted_at", name="uq_line_bot_rich_menu_type"
        ),
        UniqueConstraint(
            "line_bot_id", "rich_menu_type", "image", name="uq_line_bot_rich_menu_type_image"
        ),
    )

    @property
    def name(self) -> str:
        rich_menu = RichMenuRequest.from_json(self.rich_menu_setting)
        name: str | None = cast(str | None, rich_menu.name)
        return name if isinstance(name, str) else ""
