from dataclasses import dataclass

from src.modules.document.application import document_module
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import CurrentUser

from ...domain.repositories import DocumentRepository
from ..dtos import DocumentDto


@dataclass
class GetDocumentsQuery(Query[list[DocumentDto]]): ...


@document_module.register_handler(GetDocumentsQuery)
async def get_documents(
    pagination: PaginationQuery | None,
    document_repository: DocumentRepository,
    current_user: CurrentUser,
) -> list[DocumentDto] | tuple[int, list[DocumentDto]]:
    if pagination is None:
        documents = await document_repository.get_by_creator(current_user.id)
        return [
            DocumentDto(
                id=document.id,
                name=document.name,
                size=document.size,
                created_at=document.timestamp.created_at,
                updated_at=document.timestamp.updated_at,
                creator=document.creator.name if document.creator else None,
                status=document.status,
            )
            for document in documents
        ]

    total, documents = await document_repository.get_by_creator(
        current_user.id, page=pagination.page, size=pagination.size
    )
    return total, [
        DocumentDto(
            id=document.id,
            name=document.name,
            size=document.size,
            created_at=document.timestamp.created_at,
            updated_at=document.timestamp.updated_at,
            creator=document.creator.name if document.creator else None,
            status=document.status,
        )
        for document in documents
    ]
