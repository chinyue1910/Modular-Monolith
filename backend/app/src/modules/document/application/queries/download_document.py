from dataclasses import dataclass

from src.modules.document.application import document_module
from src.modules.shared.application.providers import StorageProvider
from src.modules.shared.domain.value_objects import FileObject
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID, CurrentUser
from ...domain.services import AccessPolicyService


@dataclass
class DownloadDocumentQuery(Query[FileObject]):
    document_id: GenericUUID


@document_module.register_handler(DownloadDocumentQuery)
async def download_document(
    query: DownloadDocumentQuery,
    storage_provider: StorageProvider,
    access_policy_service: AccessPolicyService,
    current_user: CurrentUser,
) -> FileObject:
    document = await access_policy_service.can_access_document(query.document_id, current_user.id)
    return storage_provider.get_file(
        bucket="documents",
        file_path=str(document.id),
    )
