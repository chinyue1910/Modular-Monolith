from src.modules.document.application import document_module
from src.modules.iot_infra.domain.events import ExportRawDataCompleted

from ...domain.repositories import DocumentRepository


@document_module.register_handler(ExportRawDataCompleted)
async def export_raw_data_completed(
    event: ExportRawDataCompleted, document_repository: DocumentRepository
):
    if (document := await document_repository.get_by_id(event.aggregate_id)) is None:
        return

    document.mark_success(event.size)
    await document_repository.persist(document)
