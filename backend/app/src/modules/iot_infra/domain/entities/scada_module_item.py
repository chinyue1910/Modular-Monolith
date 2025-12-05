from dataclasses import dataclass, field

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class ScadaModuleItem(Entity):
    en_name: str = field(metadata={"description": "English name"})
    zh_name: str = field(metadata={"description": "Chinese name"})
    image_name: str | None = field(
        default=None, metadata={"description": "The name of the image representing the module item"}
    )
