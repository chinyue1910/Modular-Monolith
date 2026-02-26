from abc import ABC, abstractmethod
from src.seedwork.domain.value_objects import GenericUUID


class RawDataService(ABC):
    @abstractmethod
    async def get_latest_values(
        self, sensor_tag_ids: list[GenericUUID], threshold_minute: int = 5
    ) -> dict[GenericUUID, bool]:
        """
        取得多個感測器的數值
        :param sensor_tag_ids: 感測器ID列表
        :return: 感測器ID對應的數值列表(最新)
        """
        raise NotImplementedError()
