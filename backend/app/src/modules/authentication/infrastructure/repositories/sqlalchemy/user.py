from ipaddress import IPv4Address
from typing import override

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import RolePermission as RolePermissionModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import User as UserEntity
from ....domain.repositories import UserRepository
from ....domain.value_objects import UserProfile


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
    async def get_by_account(self, account: str, skip_filter: bool = False) -> UserEntity | None:
        stmt = self._default_stmt.where(UserModel.account == account).execution_options(
            skip_filter=skip_filter
        )
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def _entity_to_model(self, entity: UserEntity) -> UserModel:
        if (instance := self._session.get(UserModel, entity.id)) is None:
            instance = UserModel(
                id=entity.id,
                account=entity.account,
                password=entity.password,
                name=entity.profile.name,
                ip=str(entity.profile.ip) if entity.profile.ip else None,
                email=entity.profile.email,
                two_factor=entity.two_factor.secret,
                verified_at=entity.verified_at,
            )
        else:
            instance.account = entity.account
            instance.password = entity.password
            instance.name = entity.profile.name
            instance.ip = str(entity.profile.ip) if entity.profile.ip else None
            instance.email = entity.profile.email
            instance.two_factor = entity.two_factor.secret
            instance.verified_at = entity.verified_at

        return instance

    @override
    async def _model_to_entity(self, model: UserModel) -> UserEntity:
        return UserEntity(
            id=GenericUUID(model.id.hex),
            account=model.account,
            profile=UserProfile(
                name=model.name,
                email=model.email,
                ip=IPv4Address(model.ip) if model.ip else None,
            ),
            password=model.password,
            two_factor=TwoFactorAuthSecret(secret=model.two_factor),
            verified_at=model.verified_at,
            permissions=[
                permission_link.name
                for role in model.active_roles
                for permission_link in role.permission_links
            ],
        )
