from dataclasses import dataclass, field
from uuid import UUID, uuid4
from typing import TypeVar, Generic

TResult = TypeVar("TResult")


@dataclass(kw_only=True)
class Query(Generic[TResult]):
    id: UUID = field(default_factory=uuid4)


@dataclass(kw_only=True)
class PaginationQuery:
    page: int = 1
    size: int = 10
