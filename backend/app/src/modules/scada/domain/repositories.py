from abc import ABC, abstractmethod
from typing import overload

from src.seedwork.domain.repositories import GenericRepository

from .entities import Scada
from .value_objects import PlantId, ScadaId


class ScadaRepository(GenericRepository[ScadaId, Scada], ABC):
    @overload
    async def get_by_plant_id(
        self, plant_id: PlantId, page: None = None, size: None = None
    ) -> list[Scada]:
        raise NotImplementedError()

    @overload
    async def get_by_plant_id(
        self, plant_id: PlantId, page: int = 1, size: int = 10
    ) -> tuple[int, list[Scada]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_by_plant_id(
        self, plant_id: PlantId, page: int | None = None, size: int | None = None
    ) -> list[Scada] | tuple[int, list[Scada]]:
        raise NotImplementedError()
