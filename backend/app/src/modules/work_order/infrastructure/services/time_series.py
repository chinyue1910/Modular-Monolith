from datetime import datetime
from typing import override

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from src.seedwork.domain.value_objects import GenericUUID
from src.modules.iot_infra.infrastructure.models import TimeSeries

from ...application.services import RawDataService


class TimeSeriesService(RawDataService):
    def __init__(self, session: Session) -> None:
        self._session: Session = session

    @override
    async def get_running_hours(self, sensor_tag_id: GenericUUID, start_at: datetime) -> int:
        stmt = select(func.count()).where(
            TimeSeries.sensor_tag_id == sensor_tag_id,
            TimeSeries.timestamp.between(start_at, datetime.now()),
            TimeSeries.value > 0,
        )
        instance = self._session.scalar(stmt)
        return instance or 0
