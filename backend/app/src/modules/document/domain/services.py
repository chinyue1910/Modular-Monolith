from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Document
from .repositories import DocumentRepository


class AccessPolicyService(DomainService):
    def __init__(self, document_repository: DocumentRepository) -> None:
        self._document_repository: DocumentRepository = document_repository

    async def can_access_document(
        self, document_id: GenericUUID, current_user_id: GenericUUID
    ) -> Document:
        documents = await self._document_repository.get_by_creator(current_user_id)

        if (
            document := next(
                (document for document in documents if document.id == document_id), None
            )
        ) is None:
            raise EntityNotFoundException(
                repository_name=self._document_repository.__class__.__name__,
                entity_id=document_id,
            )
        return document
