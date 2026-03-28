from ipaddress import IPv4Address
from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import aliased, selectinload
from sqlalchemy.sql import Select

from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.iot_infra.infrastructure.models import Scada as ScadaModel
from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import User as UserEntity
from ....domain.repositories import UserRepository
from ....domain.value_objects import UserProfile
from ...models import Role as RoleModel
from ...models import User as UserModel


class SqlAlchemyUserRepository(UserRepository, SqlAlchemyGenericRepository[UserEntity, UserModel]):
    orm_model: type[UserModel] = UserModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[UserModel]]:
        return select(UserModel).options(
            selectinload(UserModel.roles).load_only(RoleModel.id, RoleModel.active),
        )

    @override
    async def get_by_account(self, account: str, skip_filter: bool = False) -> UserEntity | None:
        stmt = self._default_stmt.where(UserModel.account == account).execution_options(
            skip_filter=skip_filter
        )
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def get_creator_by_plant_id(self, plant_id: GenericUUID) -> UserEntity | None:
        stmt = select(PlantModel).where(PlantModel.id == plant_id)
        instance = self._session.scalar(stmt)
        if instance is None or instance.created_by_id is None:
            return None
        stmt = self._default_stmt.where(UserModel.id == instance.created_by_id)
        creator = self._session.scalar(stmt)
        return await self._get_entity(creator) if creator else None

    @override
    async def get_creator_by_scada_id(self, scada_id: GenericUUID) -> UserEntity | None:
        stmt = select(ScadaModel).where(ScadaModel.id == scada_id)
        instance = self._session.scalar(stmt)
        if instance is None or instance.created_by_id is None:
            return None
        stmt = self._default_stmt.where(UserModel.id == instance.created_by_id)
        creator = self._session.scalar(stmt)
        return await self._get_entity(creator) if creator else None

    @overload
    async def get_descendants(
        self,
        user_id: GenericUUID,
        plant_id: GenericUUID | None = None,
        page: None = None,
        size: None = None,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> list[UserEntity]: ...

    @overload
    async def get_descendants(
        self,
        user_id: GenericUUID,
        plant_id: GenericUUID | None = None,
        page: int = 1,
        size: int = 10,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> tuple[int, list[UserEntity]]: ...

    @override
    async def get_descendants(
        self,
        user_id: GenericUUID,
        plant_id: GenericUUID | None = None,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> list[UserEntity] | tuple[int, list[UserEntity]]:
        cte = (
            select(UserModel).where(UserModel.id == user_id).cte(name="descendants", recursive=True)
        )
        recursive = select(UserModel).join(cte, UserModel.created_by_id == cte.c.id)
        cte = aliased(UserModel, cte.union_all(recursive))

        stmt = (
            select(cte)
            .options(selectinload(cte.roles).load_only(RoleModel.id, RoleModel.active))
            .execution_options(skip_filter=skip_filter)
        )

        if not include_self:
            stmt = stmt.where(cte.id != user_id)

        if plant_id:
            stmt = stmt.join(UserModel.roles).where(
                RoleModel.active.is_(True), RoleModel.plants.any(PlantModel.id == plant_id)
            )

        if page is not None and size is not None:
            total, users = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(user) for user in users]

        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_role_id(self, role_id: GenericUUID) -> list[UserEntity]:
        stmt = self._default_stmt.where(UserModel.roles.any(RoleModel.id == role_id))
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_creator_id(self, user_id: GenericUUID) -> list[UserEntity]:
        stmt = self._default_stmt.where(UserModel.created_by_id == user_id)
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[UserEntity]:
        stmt = self._default_stmt.join(UserModel.roles).where(
            RoleModel.active.is_(True), RoleModel.plants.any(PlantModel.id == plant_id)
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_ancestors(
        self, user_id: GenericUUID, skip_filter: bool = False, include_self: bool = False
    ) -> list[UserEntity]:
        cte = select(UserModel).where(UserModel.id == user_id).cte(name="ancestors", recursive=True)
        recursive = select(UserModel).join(cte, UserModel.id == cte.c.created_by_id)
        cte = aliased(UserModel, cte.union_all(recursive))

        stmt = (
            select(cte)
            .options(selectinload(cte.roles).load_only(RoleModel.id, RoleModel.active))
            .execution_options(skip_filter=skip_filter)
        )

        if not include_self:
            stmt = stmt.where(cte.id != user_id)

        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: UserEntity) -> UserModel:
        stmt = select(RoleModel).where(RoleModel.id.in_(entity.role_ids))
        roles = self._session.scalars(stmt).all()

        if (instance := self._session.get(UserModel, entity.id)) is None:
            instance = UserModel(
                id=entity.id,
                account=entity.account,
                password=entity.password,
                name=entity.profile.name,
                ip=str(entity.profile.ip) if entity.profile.ip else None,
                email=entity.profile.email,
                two_factor=entity.two_factor.secret,
                alert_severity=entity.alert_severity,
                roles=roles,
            )
        else:
            instance.account = entity.account
            instance.password = entity.password
            instance.name = entity.profile.name
            instance.ip = str(entity.profile.ip) if entity.profile.ip else None
            instance.email = entity.profile.email
            instance.two_factor = entity.two_factor.secret
            instance.alert_severity = entity.alert_severity
            instance.roles.clear()
            instance.roles.extend(roles)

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
            two_factor=TwoFactorAuthSecret(secret=model.two_factor),
            password=model.password,
            alert_severity=model.alert_severity,
            created_by_id=GenericUUID(model.created_by_id.hex) if model.created_by_id else None,
            role_ids=[GenericUUID(role.id.hex) for role in model.active_roles],
        )
