from src.seedwork.domain.entities import Entity


class Scada(Entity):
    name: str
    active: bool
    json_setting: str | None = None
    page: str | None = None
    path: str | None = None


class Plant(Entity):
    name: str
