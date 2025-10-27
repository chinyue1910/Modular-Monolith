from dataclasses import dataclass

from src.seedwork.domain.entities import AggregateRoot


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str
    email: str

    @property
    def is_root(self) -> bool:
        return self.account == "root"