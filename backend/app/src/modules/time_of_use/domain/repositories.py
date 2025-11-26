from abc import ABC, abstractmethod
from datetime import date

from src.seedwork.domain.repositories import GenericRepository

from .entities import TimeOfUse, Plant, Area
from .value_objects import EnergyCumulativeDataPoint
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


class AreaRepository(GenericRepository[Area], ABC):
    @abstractmethod
    async def get_minute_data_by_sensor_tags(
        self,
        sensor_tag_ids: list[GenericUUID],
        start_date: date,
        end_date: date,
    ) -> list[EnergyCumulativeDataPoint]:
        raise NotImplementedError()
