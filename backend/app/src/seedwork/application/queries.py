from dataclasses import dataclass, field
from typing import Generic, TypeVar

from ..domain.value_objects import GenericUUID

TResult = TypeVar("TResult")


@dataclass(kw_only=True)
class Query(Generic[TResult]):
    id: GenericUUID = field(default_factory=GenericUUID.next_id)


@dataclass(kw_only=True)
class PaginationQuery:
    page: int = 1
    size: int = 10
