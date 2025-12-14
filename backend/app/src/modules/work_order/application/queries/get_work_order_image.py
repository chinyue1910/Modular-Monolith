from dataclasses import dataclass, field
from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.work_order.application import work_order_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from src.modules.shared.domain.value_objects import FileObject
from src.modules.shared.application.providers import StorageProvider


@dataclass(kw_only=True)
class GetWorkOrderImageQuery(Query[FileObject]):
    work_order_id: GenericUUID = field(metadata={"description": "工單 ID"})
    image_id: GenericUUID = field(metadata={"description": "圖片 ID"})


@work_order_module.add_query_handler(GetWorkOrderImageQuery)
async def get_work_order_image(
    query: GetWorkOrderImageQuery,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    storage_provider: StorageProvider,
) -> FileObject:
    current_user = await oauth2_provider.get_current_user()
    work_order = await access_policy_service.can_access_work_order(
        work_order_id=query.work_order_id, current_user_id=current_user.id
    )
    return storage_provider.get_file(
        bucket="work_order", file_path=f"{work_order.id}/{query.image_id}"
    )
