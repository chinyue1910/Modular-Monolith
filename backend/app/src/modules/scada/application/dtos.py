from dataclasses import dataclass
from ..domain.value_objects import ScadaId


@dataclass(kw_only=True)
class ScadaDto:
    id: ScadaId
    name: str
    active: bool
    json_setting: str | None = None
    page: str | None = None
    path: str | None = None
