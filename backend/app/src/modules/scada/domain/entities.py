from src.seedwork.domain.entities import Entity, AggregateRoot
from .value_objects import ScadaId, UserId


class Scada(Entity[ScadaId]):
    name: str
    active: bool
    json_setting: str | None = None
    page: str | None = None
    path: str | None = None


class User(Entity[UserId]):
    name: str
