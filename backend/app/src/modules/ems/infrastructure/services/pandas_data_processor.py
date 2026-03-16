from datetime import datetime, timedelta
from typing import override

import pandas as pd
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from src.modules.iot_infra.infrastructure.models import TimeSeries as TimeSeriesModel
from src.seedwork.domain.value_objects import GenericUUID

from ...application.services import ConsumptionDataProcessor


class PandasDataProcessor(ConsumptionDataProcessor):
    def __init__(self, session: Session):
        self._session: Session = session

    @override
    async def get_minute_data_by_sensor_tags(
        self, sensor_tag_ids: list[GenericUUID], ranges: list[tuple[datetime, datetime]]
    ) -> pd.DataFrame:
        stmt = select(TimeSeriesModel).where(
            TimeSeriesModel.sensor_tag_id.in_(sensor_tag_ids),
            or_(
                *(
                    TimeSeriesModel.timestamp.between(
                        start - timedelta(minutes=30), end + timedelta(minutes=30)
                    )
                    for start, end in ranges
                )
            ),
        )
        time_series = self._session.scalars(stmt).all()

        if not time_series:
            return pd.DataFrame(columns=["timestamp", "value"])

        return (
            pd.DataFrame(  # pyright: ignore[reportUnknownMemberType]
                [{"timestamp": ts.timestamp, "value": ts.value} for ts in time_series],
                columns=["timestamp", "value"],
            )
            .groupby("timestamp")["value"]
            .sum()
            .reset_index()
        )
