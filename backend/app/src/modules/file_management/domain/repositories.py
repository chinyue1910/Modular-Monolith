from abc import ABC, abstractmethod

from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Role, User


class UserRepository(GenericRepository[User], ABC):
    @abstractmethod
    async def get_descendants(self, entity_id: GenericUUID) -> list[User]:
        raise NotImplementedError()


class RoleRepository(GenericRepository[Role], ABC):
    @abstractmethod
    async def get_by_user_id(self, entity_id: GenericUUID) -> list[Role]:
        raise NotImplementedError()
