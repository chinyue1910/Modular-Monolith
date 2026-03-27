from src.modules.document.application import document_module
from src.modules.iot_infra.domain.events import ExportRawDataRequested

from ...domain.entities import Document
from ...domain.repositories import DocumentRepository


@document_module.register_handler(ExportRawDataRequested)
async def export_raw_data_requested(
    event: ExportRawDataRequested, document_repository: DocumentRepository
):
    document = Document.create(
        event.name,
        event,
        {
            "access_token": event.access_token,
            "sensor_tag_ids": event.sensor_tag_ids,
            "start_at": event.start_at,
            "end_at": event.end_at,
        },
    )
    await document_repository.add(document)
