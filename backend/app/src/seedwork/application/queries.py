from dataclasses import dataclass, field
from typing import Generic, TypeVar
from uuid import UUID, uuid4

from ..domain.value_objects import GenericUUID

TResult = TypeVar("TResult")


@dataclass(kw_only=True)
class Query(Generic[TResult]):
    id: UUID = field(default_factory=uuid4)
    trigger_by_id: GenericUUID | None = field(default=None, metadata={"description": "觸發者 ID"})


@dataclass(kw_only=True)
class PaginationQuery:
    page: int = 1
    size: int = 10
