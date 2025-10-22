from dataclasses import dataclass

from src.seedwork.domain.entities import Entity


@dataclass(kw_only=True)
class User(Entity):
    account: str
    email: str

    @property
    def is_root(self) -> bool:
        return self.account == "root"
