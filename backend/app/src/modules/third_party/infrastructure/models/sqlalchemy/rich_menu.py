from typing import TYPE_CHECKING, Any
from uuid import UUID

from linebot.v3.messaging.models import RichMenuRequest
from sqlalchemy import JSON, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.seedwork.infrastructure.database import Base, SoftDeleteMixin, TimestampMixin

from ....domain.value_object import RichMenuType

if TYPE_CHECKING:
    from .line_bot import ThirdPartyLineBot


class ThirdPartyRichMenu(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "rich_menus"
    
    id: Mapped[UUID] = mapped_column(primary_key=True)
    rich_menu_id: Mapped[str] = mapped_column(unique=True, nullable=False)
    rich_menu_setting: Mapped[Any] = mapped_column(JSON, nullable=False)
    image: Mapped[str | None]
    rich_menu_type: Mapped[RichMenuType] = mapped_column(Enum(RichMenuType), nullable=False)

    line_bot_id: Mapped[UUID] = mapped_column(ForeignKey("line_bots.id", ondelete="CASCADE"))
    line_bot: Mapped["ThirdPartyLineBot"] = relationship(back_populates="rich_menus")

    __local_table_args__ = (
        UniqueConstraint(
            "line_bot_id", "rich_menu_type", "deleted_at", name="uq_line_bot_rich_menu_type"
        ),
        UniqueConstraint(
            "line_bot_id", "rich_menu_type", "image", name="uq_line_bot_rich_menu_type_image"
        ),
    )

    @property
    def name(self) -> str:
        rich_menu_name = RichMenuRequest.from_json(self.rich_menu_setting).name
        return rich_menu_name or ""
