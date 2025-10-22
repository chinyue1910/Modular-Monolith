from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import Document
from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class User(Entity):
    created_role_ids: list[GenericUUID] = field(default_factory=list, repr=False)


@dataclass(kw_only=True)
class Role(Entity):
    documents: list[Document] = field(default_factory=list, repr=False)
