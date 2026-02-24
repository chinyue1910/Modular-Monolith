from datetime import datetime, timedelta
from typing import override

from sqlalchemy import select
from sqlalchemy.orm import Session
from collections import defaultdict

from src.seedwork.domain.value_objects import GenericUUID
from src.modules.iot_infra.infrastructure.models import TimeSeries

from ...application.services import RawDataService


class TimeSeriesService(RawDataService):
    def __init__(self, session: Session) -> None:
        self._session: Session = session

    @override
    async def get_latest_values(
        self, sensor_tag_ids: list[GenericUUID]
    ) -> dict[GenericUUID, list[float | None]]:
        stmt = (
            select(TimeSeries)
            .where(
                TimeSeries.sensor_tag_id.in_(sensor_tag_ids),
                TimeSeries.timestamp > datetime.now() - timedelta(hours=1),
            )
            .order_by(TimeSeries.timestamp.asc())
        )
        instances = self._session.scalars(stmt)

        result: dict[GenericUUID, list[float | None]] = defaultdict(list)
        for instance in instances:
            result[GenericUUID(instance.sensor_tag_id.hex)].append(instance.value)
        return result
