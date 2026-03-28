from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import aliased, joinedload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Creator as CreatorEntity
from ....domain.entities import Document as DocumentEntity
from ....domain.repositories import DocumentRepository
from ...models import Document as DocumentModel


class SqlAlchemyDocumentRepository(
    DocumentRepository, SqlAlchemyGenericRepository[DocumentEntity, DocumentModel]
):
    orm_model: type[DocumentModel] = DocumentModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[DocumentModel]]:
        return select(DocumentModel).options(
            joinedload(DocumentModel.created_by).load_only(UserModel.id, UserModel.name),
        )

    @overload
    async def get_by_creator(
        self, created_by_id: GenericUUID, page: None = None, size: None = None
    ) -> list[DocumentEntity]: ...

    @overload
    async def get_by_creator(
        self, created_by_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[DocumentEntity]]: ...

    @override
    async def get_by_creator(
        self, created_by_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[DocumentEntity] | tuple[int, list[DocumentEntity]]:
        cte = (
            select(UserModel)
            .where(UserModel.id == created_by_id)
            .cte(name="descendants", recursive=True)
        )
        recursive = select(UserModel).join(cte, UserModel.created_by_id == cte.c.id)
        cte = aliased(UserModel, cte.union_all(recursive))

        stmt = self._default_stmt.join(cte, DocumentModel.created_by_id.in_(select(cte.id)))

        if page is not None and size is not None:
            total, documents = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(document) for document in documents]

        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: DocumentEntity) -> DocumentModel:
        if (instance := self._session.get(DocumentModel, entity.id)) is None:
            instance = DocumentModel(
                id=entity.id,
                name=entity.name,
                size=entity.size,
                status=entity.status,
                reason=entity.reason,
            )
        else:
            instance.name = entity.name
            instance.size = entity.size
            instance.status = entity.status
            instance.reason = entity.reason
        return instance

    @override
    async def _model_to_entity(self, model: DocumentModel) -> DocumentEntity:
        return DocumentEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            size=model.size,
            status=model.status,
            reason=model.reason,
            creator=CreatorEntity(id=GenericUUID(model.created_by_id.hex), name=model.creator)
            if model.created_by and model.created_by_id
            else None,
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
