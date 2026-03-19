from src.modules.document.application import document_module
from src.modules.iot_infra.domain.events import ExportRawDataCompleted

from ...domain.value_object import DownloadMessage
from ..providers import NotifyProvider


@document_module.register_handler(ExportRawDataCompleted)
async def export_raw_data_completed(event: ExportRawDataCompleted, notify_provider: NotifyProvider):
    await notify_provider.send_personal_message(
        access_token=event.access_token,
        message=DownloadMessage(
            document_id=event.aggregate_id,
            message=f"匯出原始資料 {event.name} 已完成",
        ),
    )
