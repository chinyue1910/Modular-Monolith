from dataclasses import asdict, dataclass

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.file_management.application import file_management_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ...application.dtos import DocumentDto
from ...domain.repositories import RoleRepository


@dataclass
class GetUserDocumentsQuery(Query[list[DocumentDto]]):
    user_id: GenericUUID


@file_management_module.handler(GetUserDocumentsQuery)
async def get_user_documents(
    query: GetUserDocumentsQuery,
    role_repository: RoleRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
) -> list[DocumentDto]:
    current_user = await oauth2_provider.get_current_user()
    user = await access_policy_service.can_access_user(
        user_id=query.user_id, current_user_id=current_user.id
    )
    roles = await role_repository.get_by_user_id(user.id)
    documents = {document.type: document for role in roles for document in role.documents}.values()
    return [DocumentDto(**asdict(document)) for document in documents]
