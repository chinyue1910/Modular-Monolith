from datetime import datetime
from typing import override

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from src.seedwork.domain.value_objects import GenericUUID, DeviceTypeEnum
from src.modules.iot_infra.infrastructure.models import TimeSeries, Node as Device

from ...application.services import RawDataService


class TimeSeriesService(RawDataService):
    def __init__(self, session: Session) -> None:
        self._session: Session = session

    async def _get_device_type(self, device_id: GenericUUID) -> "Device | None":
        stmt = select(Device).where(Device.id == device_id, Device.device_type.isnot(None))
        return self._session.scalar(stmt)

    async def _get_power_meter_running_hours(self, device: "Device", start_at: datetime) -> int:
        sensor_tag_id = next(
            (sensor_tag.id for sensor_tag in device.sensor_tags if sensor_tag.data_type == "power"),
            None,
        )

        if sensor_tag_id is None:
            return 0

        stmt = select(func.count()).where(
            TimeSeries.sensor_tag_id == sensor_tag_id,
            TimeSeries.timestamp > start_at,
            TimeSeries.value > 0,
        )
        instance = self._session.scalar(stmt)
        return instance or 0

    @override
    async def get_running_hours(self, device_id: GenericUUID, start_at: datetime) -> int:
        if (device := await self._get_device_type(device_id)) is None:
            return 0

        match device.device_type:
            case DeviceTypeEnum.power_meter:
                return await self._get_power_meter_running_hours(device, start_at)
            case _:
                return 0
