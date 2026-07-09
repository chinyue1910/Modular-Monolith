from dataclasses import dataclass, field

from ..domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class Query[TResult]:
    id: GenericUUID = field(default_factory=GenericUUID.next_id)


@dataclass(kw_only=True)
class PaginationQuery:
    page: int = 1
    size: int = 10
