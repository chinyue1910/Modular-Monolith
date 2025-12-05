from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot

from .scada_module_item import ScadaModuleItem


@dataclass(kw_only=True)
class ScadaModule(AggregateRoot):
    en_name: str = field(metadata={"description": "English name"})
    zh_name: str = field(metadata={"description": "Chinese name"})
    module_items: list[ScadaModuleItem] = field(
        default_factory=list, repr=False, metadata={"description": "List of module items"}
    )
