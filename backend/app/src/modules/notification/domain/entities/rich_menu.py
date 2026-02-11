from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity

from ..value_object import RichMenuType


@dataclass(kw_only=True)
class RichMenu(Entity):
    rich_menu_id: str = field(metadata={"description": "The ID of the rich menu"})
    rich_menu_setting: str = field(metadata={"description": "The setting of the rich menu"})
    image: str | None = field(default=None, metadata={"description": "The image of the rich menu"})
    rich_menu_type: RichMenuType | None = field(
        default=None, metadata={"description": "The type of the rich menu"}
    )
