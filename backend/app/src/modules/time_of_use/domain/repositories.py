from abc import ABC, abstractmethod
from datetime import date

from src.seedwork.domain.repositories import GenericRepository

from .entities import TimeOfUse, Plant, Node
from src.seedwork.domain.value_objects import GenericUUID


class TimeOfUseRepository(GenericRepository[TimeOfUse], ABC):
    @abstractmethod
    async def get_by_tariff_id(self, tariff_id: GenericUUID) -> TimeOfUse | None:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_start_date(self, start_date: date) -> TimeOfUse | None:
        raise NotImplementedError()


class PlantRepository(GenericRepository[Plant], ABC):
    @abstractmethod
    async def get_by_user_id(self, user_id: GenericUUID) -> list[Plant]:
        raise NotImplementedError()


class NodeRepository(GenericRepository[Node], ABC): ...
