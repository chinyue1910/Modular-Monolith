from dataclasses import dataclass, field
from typing import Generic, TypeVar

from ..domain.value_objects import GenericUUID

TResult = TypeVar("TResult")


@dataclass(kw_only=True)
class Query(Generic[TResult]):
    id: GenericUUID = field(default_factory=GenericUUID.next_id)
    trigger_by_id: GenericUUID | None = field(default=None, metadata={"description": "觸發者 ID"})


@dataclass(kw_only=True)
class PaginationQuery:
    page: int = 1
    size: int = 10
