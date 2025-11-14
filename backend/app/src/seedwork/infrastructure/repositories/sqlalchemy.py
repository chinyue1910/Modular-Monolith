from abc import ABC, abstractmethod
from typing import Generic, Type, TypeVar, overload

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from src.seedwork.infrastructure.database import SoftDeleteMixin

from ...domain.entities import AggregateRoot
from ...domain.events import DomainEvent
from ...domain.exceptions import EntityNotFoundException, SoftDeleteException
from ...domain.repositories import GenericRepository
from ...domain.value_objects import GenericUUID
from ..database import Base

TEntity = TypeVar("TEntity", bound=AggregateRoot)
TModel = TypeVar("TModel", bound=Base)


class Removed:
    def __repr__(self):
        return "<Removed entity>"

    def __str__(self):
        return "<Removed entity>"


REMOVED = Removed()


class SqlAlchemyGenericRepository(GenericRepository[TEntity], Generic[TEntity, TModel], ABC):
    orm_model: Type[TModel]

    def __init__(self, session: Session):
        self._session = session
        self._identity_map: dict[GenericUUID, TEntity | Removed] = dict()

    async def _paginate(
        self, stmt: Select, page: int = 1, size: int = 10
    ) -> tuple[int, list[TModel]]:
        total_stmt = select(func.count()).select_from(stmt.subquery())
        items_stmt = stmt.offset((page - 1) * size).limit(size)

        total = self._session.scalar(total_stmt) or 0
        items = list(self._session.scalars(items_stmt).unique().all())
        return total, items

    async def get_by_id(self, entity_id: GenericUUID, skip_filter: bool = False) -> TEntity | None:
        stmt = (
            select(self.orm_model)
            .where(getattr(self.orm_model, "id") == entity_id)
            .execution_options(
                skip_filter=skip_filter and issubclass(self.orm_model, SoftDeleteMixin)
            )
        )
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    async def get_by_ids(
        self, entity_ids: list[GenericUUID], skip_filter: bool = False
    ) -> list[TEntity]:
        stmt = (
            select(self.orm_model)
            .where(getattr(self.orm_model, "id").in_(entity_ids))
            .execution_options(
                skip_filter=skip_filter and issubclass(self.orm_model, SoftDeleteMixin)
            )
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances if instance is not None]

    @overload
    async def get_all(
        self, page: None = None, size: None = None, skip_filter: bool = False
    ) -> list[TEntity]: ...

    @overload
    async def get_all(
        self, page: int = 1, size: int = 10, skip_filter: bool = False
    ) -> tuple[int, list[TEntity]]: ...

    async def get_all(
        self, page: int | None = None, size: int | None = None, skip_filter: bool = False
    ) -> list[TEntity] | tuple[int, list[TEntity]]:
        stmt = select(self.orm_model).execution_options(
            skip_filter=skip_filter and issubclass(self.orm_model, SoftDeleteMixin)
        )
        if page is not None and size is not None:
            total, instances = await self._paginate(stmt, page or 1, size or 10)
            return total, [
                await self._get_entity(instance) for instance in instances if instance is not None
            ]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances if instance is not None]

    async def add(self, entity: TEntity):
        self._identity_map[entity.id] = entity
        instance = await self._entity_to_model(entity)
        self._session.add(instance)

    async def persist(self, entity: TEntity):
        if entity.id not in self._identity_map:
            raise EntityNotFoundException(repository=self, entity_id=entity.id)

        if self._identity_map[entity.id] is REMOVED:
            raise EntityNotFoundException(repository=self, entity_id=entity.id)

        instance = await self._entity_to_model(entity)
        self._session.merge(instance)

    async def persist_all(self):
        for entity in self._identity_map.values():
            if not isinstance(entity, Removed):
                await self.persist(entity)

    async def collect_events(self) -> list[DomainEvent]:
        return [
            event
            for entity in self._identity_map.values()
            if not isinstance(entity, Removed)
            for event in entity.collect_events()
        ]

    async def remove(self, entity: TEntity):
        if entity.id in self._identity_map:
            if self._identity_map[entity.id] is REMOVED:
                raise EntityNotFoundException(repository=self, entity_id=entity.id)
            self._identity_map[entity.id] = REMOVED

        stmt = select(self.orm_model).where(getattr(self.orm_model, "id") == entity.id)
        instance = self._session.scalar(stmt)
        if not instance:
            raise EntityNotFoundException(repository=self, entity_id=entity.id)

        self._session.delete(instance)

    async def restore(self, entity: TEntity):
        if entity.id not in self._identity_map or self._identity_map[entity.id] is not REMOVED:
            raise EntityNotFoundException(repository=self, entity_id=entity.id)

        instance = await self._entity_to_model(entity)
        if not isinstance(instance, SoftDeleteMixin):
            raise SoftDeleteException(repository=self, entity_id=entity.id)

        instance.deleted_at = None
        self._identity_map[entity.id] = entity
        self._session.merge(instance)

    async def _get_entity(self, instance: TModel) -> TEntity:
        entity = await self._model_to_entity(instance)
        if entity.id in self._identity_map:
            if isinstance(self._identity_map[entity.id], Removed):
                raise EntityNotFoundException(repository=self, entity_id=entity.id)

            cached_entity = self._identity_map[entity.id]
            if not isinstance(cached_entity, Removed):
                return cached_entity

        self._identity_map[entity.id] = entity
        return entity

    @abstractmethod
    async def _entity_to_model(self, entity: TEntity) -> TModel:
        raise NotImplementedError()

    @abstractmethod
    async def _model_to_entity(self, model: TModel) -> TEntity:
        raise NotImplementedError()
