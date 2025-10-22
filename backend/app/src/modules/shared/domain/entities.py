from dataclasses import dataclass

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class User(Entity):
    account: str
