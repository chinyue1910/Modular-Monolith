from pydantic import BaseModel
from typing import TypeVar, Generic

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class PaginationResponse(BaseModel, Generic[SchemaT]):
    page: int
    size: int
    total: int
    items: list[SchemaT]
