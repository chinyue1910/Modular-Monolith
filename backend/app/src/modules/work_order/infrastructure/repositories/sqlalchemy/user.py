from typing import override

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import RolePermission as RolePermissionModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import User as UserEntity
from ....domain.repositories import UserRepository


class SqlAlchemyUserRepository(UserRepository, SqlAlchemyGenericRepository[UserEntity, UserModel]):
    orm_model: type[UserModel] = UserModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[UserModel]]:
        return select(UserModel).options(
            selectinload(UserModel.roles)
            .load_only(RoleModel.id, RoleModel.active)
            .selectinload(RoleModel.permission_links)
            .load_only(RolePermissionModel.name),
        )

    @override
    async def _entity_to_model(self, entity: UserEntity) -> UserModel:
        if (instance := self._session.get(UserModel, entity.id)) is None:
            raise EntityNotFoundException(
                repository_name=self.__class__.__name__, entity_id=entity.id
            )
        return instance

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
