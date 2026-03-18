from typing import Annotated

from fastapi import Depends

from src.modules.document.application import document_module
from src.seedwork.infrastructure.database import DataBaseSession, get_generic_session

from ..domain.repositories import DocumentRepository
from ..domain.services import AccessPolicyService
from .repositories import SqlAlchemyDocumentRepository


@document_module.register_dependency(DocumentRepository)
async def get_document_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyDocumentRepository:
    return SqlAlchemyDocumentRepository(session.connection)


@document_module.register_dependency(AccessPolicyService)
async def get_access_policy_service(
    document_repository: Annotated[DocumentRepository, Depends(get_document_repository)],
) -> AccessPolicyService:
    return AccessPolicyService(document_repository)
