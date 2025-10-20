from dataclasses import dataclass


from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.queries import Query

from ...domain.repositories import RoleRepository
from ..dtos import DocumentDto


@dataclass
class GetDocumentsQuery(Query[list[DocumentDto]]):
    current_user_id: UserId



async def get_documents(
    query: GetDocumentsQuery,
    role_repository: RoleRepository,
) -> list[DocumentDto]:
    roles = await role_repository.get_by_user_id(query.current_user_id)
    documents = {document.type: document for role in roles for document in role.documents}.values()
    return [DocumentDto(type=document.type, title=document.title) for document in documents]
