from uuid import UUID, uuid4
from typing import Any
from pydantic import GetCoreSchemaHandler


class GenericUUID(UUID):
    def __eq__(self, other):
        return type(self) is type(other) and super().__eq__(other)

    def __hash__(self):
        return hash((type(self), super().__hash__()))

    @classmethod
    def next_id(cls):
        return cls(int=uuid4().int)

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: Any, handler: GetCoreSchemaHandler):
        return handler.generate_schema(UUID)


class ValueObject: ...
