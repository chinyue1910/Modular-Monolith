from abc import ABC, abstractmethod
from datetime import datetime

from src.seedwork.domain.value_objects import GenericUUID


class RawDataService(ABC):
    @abstractmethod
    async def get_running_hours(self, device_id: GenericUUID, start_at: datetime) -> int:
        raise NotImplementedError()
