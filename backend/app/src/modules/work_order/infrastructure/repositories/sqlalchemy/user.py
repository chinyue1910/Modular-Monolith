from typing import override

from sqlalchemy import and_, select

from src.modules.identity.infrastructure.models import (
    User as UserModel,
)
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import (
    User as UserEntity,
)
from ....domain.repositories import UserRepository


class SqlAlchemyUserRepository(UserRepository, SqlAlchemyGenericRepository[UserEntity, UserModel]):
    orm_model: type[UserModel] = UserModel

    @override
    async def _entity_to_model(self, entity: UserEntity) -> UserModel:
        stmt = select(UserModel).where(UserModel.id == entity.id)
        model = self._session.scalar(stmt)
        if model is None:
            raise EntityNotFoundException(
                repository_name=self.__class__.__name__, entity_id=entity.id
            )
        return model

    @override
    async def _model_to_entity(self, model: UserModel) -> UserEntity:
        return UserEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            permissions=[
                permission_link.name
                for role in model.active_roles
                for permission_link in role.permission_links
            ],
        )
