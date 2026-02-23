from abc import ABC, abstractmethod
from src.seedwork.domain.value_objects import GenericUUID


class RawDataService(ABC):
    @abstractmethod
    async def get_latest_value(self, sensor_tag_ids: list[GenericUUID]) -> dict[GenericUUID, float]:
        raise NotImplementedError()
