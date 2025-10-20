from dataclasses import dataclass

from src.seedwork.domain.entities import Entity

from .value_objects import UserId


@dataclass(kw_only=True)
class User(Entity[UserId]):
    account: str
    email: str
