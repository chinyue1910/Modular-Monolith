import io
from collections.abc import Awaitable
from typing import Callable

import pandas as pd

from src.modules.document.application import document_module
from src.modules.document.domain.events import ExportRawDataRequestAccepted
from src.modules.iot_infra.domain.events import ExportRawDataCompleted, ExportRawDataFailed
from src.modules.shared.application.providers import StorageProvider
from src.modules.shared.domain.value_objects import FileObject
from src.seedwork.domain.events import DomainEvent

from ...domain.repositories import SensorTagRepository


@document_module.register_handler(ExportRawDataRequestAccepted)
async def export_raw_data_accepted(
    event: ExportRawDataRequestAccepted,
    sensor_tag_repository: SensorTagRepository,
    storage_provider: StorageProvider,
    publish_event: Callable[[DomainEvent], Awaitable[None]],
):
    sensor_tags = await sensor_tag_repository.get_by_ids(event.sensor_tag_ids)

    # 建立完整的分鐘級時間索引，預設值為 None
    full_index = pd.date_range(event.start_datetime, event.end_datetime, freq="min")

    io_data = io.BytesIO()
    try:
        with pd.ExcelWriter(io_data, engine="openpyxl") as writer:
            for sensor_tag in sensor_tags:
                time_series = await sensor_tag_repository.get_latest_values(
                    [sensor_tag.id], event.start_datetime, event.end_datetime
                )

                full_series = pd.Series(data=None, index=full_index, dtype="object")
                actual_series = pd.Series(time_series[sensor_tag.id], dtype="object")
                full_series.update(actual_series)
                full_series.to_excel(writer, sheet_name=sensor_tag.name, index=False)  # pyright: ignore[reportUnknownMemberType]

        _ = io_data.seek(0)
        storage_provider.upload_file(
            bucket="document",
            object_name=event.name,
            file=FileObject(
                filename=event.name,
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                size=io_data.tell(),
                stream=io_data,
            ),
        )
    except Exception as ex:
        await publish_event(
            ExportRawDataFailed(
                aggregate_id=event.aggregate_id,
                aggregate_type=event.aggregate_type,
                event_type=ExportRawDataFailed.__name__,
                access_token=event.access_token,
                name=event.name,
                reason=str(ex),
            )
        )
    else:
        await publish_event(
            ExportRawDataCompleted(
                aggregate_id=event.aggregate_id,
                aggregate_type=event.aggregate_type,
                event_type=ExportRawDataCompleted.__name__,
                access_token=event.access_token,
                name=event.name,
                size=io_data.tell(),
            )
        )
    finally:
        io_data.close()
