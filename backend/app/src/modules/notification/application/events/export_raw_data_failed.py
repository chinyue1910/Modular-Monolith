from src.modules.document.application import document_module
from src.modules.iot_infra.domain.events import ExportRawDataFailed

from ...domain.value_object import DownloadMessage
from ..providers import NotifyProvider


@document_module.register_handler(ExportRawDataFailed)
async def export_raw_data_failed(event: ExportRawDataFailed, notify_provider: NotifyProvider):
    await notify_provider.send_personal_message(
        access_token=event.access_token,
        message=DownloadMessage(
            document_id=event.aggregate_id,
            message=f"匯出原始資料 {event.name} 失敗",
            reason=event.reason,
        ),
    )
