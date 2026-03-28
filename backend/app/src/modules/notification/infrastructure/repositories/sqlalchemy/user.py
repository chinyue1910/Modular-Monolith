from typing import override

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from src.modules.alarm.domain.value_objects import AlertSeverity
from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Plant as PlantEntity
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
            .selectinload(RoleModel.plants)
            .load_only(PlantModel.id),
        )

    @override
    async def get_by_account(self, account: str) -> UserEntity | None:
        stmt = self._default_stmt.where(UserModel.account == account)
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def get_by_two_factor_secret(self, secret: str) -> UserEntity | None:
        stmt = self._default_stmt.where(UserModel.two_factor == secret)
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def _entity_to_model(self, entity: UserEntity) -> UserModel:
        if (instance := self._session.get(UserModel, entity.id)) is None:
            instance = UserModel(
                id=entity.id,
                account=entity.account,
                name=entity.name,
                email=entity.email,
                password=entity.password,
                two_factor=entity.two_factor.secret,
                verified_at=entity.verified_at,
            )
        else:
            instance.account = entity.account
            instance.name = entity.name
            instance.email = entity.email
            instance.password = entity.password
            instance.two_factor = entity.two_factor.secret
            instance.verified_at = entity.verified_at
        return instance

    @override
    async def _model_to_entity(self, model: UserModel) -> UserEntity:
        return UserEntity(
            id=GenericUUID(model.id.hex),
            account=model.account,
            name=model.name,
            email=model.email,
            password=model.password,
            two_factor=TwoFactorAuthSecret(secret=model.two_factor),
            verified_at=model.verified_at,
            alert_severity=AlertSeverity(model.alert_severity) if model.alert_severity else None,
            plants=[
                PlantEntity(id=GenericUUID(plant.id.hex))
                for role in model.active_roles
                for plant in role.plants
            ],
        )
