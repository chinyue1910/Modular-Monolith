from src.modules.document.application import document_module
from src.modules.iot_infra.domain.events import ExportRawDataRequested
import pandas as pd

from ...domain.repositories import SensorTagRepository


@document_module.register_handler(ExportRawDataRequested)
async def export_raw_data_requested(
    event: ExportRawDataRequested, sensor_tag_repository: SensorTagRepository
):
    result = await sensor_tag_repository.get_latest_values(
        event.sensor_tag_ids, event.start_datetime, event.end_datetime
    )
