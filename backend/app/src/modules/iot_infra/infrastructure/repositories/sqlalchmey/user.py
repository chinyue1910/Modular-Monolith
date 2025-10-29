from dataclasses import asdict

from sqlalchemy import and_, select
from sqlalchemy.orm import aliased

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import SoftDeleteMixin
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Role as RoleEntity
from ....domain.entities import User as UserEntity
from ....domain.repositories import UserRepository
from ...models import Plant as PlantModel
from ...models import Role as RoleModel
from ...models import User as UserModel


class SqlAlchemyUserRepository(UserRepository, SqlAlchemyGenericRepository[UserEntity, UserModel]):
    orm_model = UserModel

    async def get_by_tenant_id(
        self, tenant_id: GenericUUID | None, skip_filter: bool = False
    ) -> list[UserEntity]:
        stmt = (
            select(UserModel)
            .where(UserModel.tenant_id == tenant_id)
            .execution_options(skip_filter=skip_filter and issubclass(UserModel, SoftDeleteMixin))
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def get_by_plant_id(
        self, plant_id: GenericUUID, skip_filter: bool = False
    ) -> list[UserEntity]:
        stmt = (
            select(UserModel)
            .where(
                UserModel.roles.any(
                    and_(
                        RoleModel.active.is_(True), RoleModel.plants.any(PlantModel.id == plant_id)
                    )
                )
            )
            .execution_options(skip_filter=skip_filter and issubclass(UserModel, SoftDeleteMixin))
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def get_descendants(
        self,
        user_id: GenericUUID,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> list[UserEntity]:
        cte = select(UserModel).where(UserModel.id == user_id).cte(name="descendants", recursive=True)
        cte_alias = aliased(cte)
        recursive = select(UserModel).join(cte_alias, UserModel.created_by_id == cte_alias.c.id)
        cte = aliased(UserModel, cte.union_all(recursive))

        stmt = select(cte).execution_options(
            skip_filter=skip_filter and issubclass(UserModel, SoftDeleteMixin)
        )

        if not include_self:
            stmt = stmt.where(cte.id != user_id)

        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    async def __entity_to_model(self, entity: UserEntity) -> UserModel:
        stmt = select(RoleModel).where(RoleModel.id.in_([role.id.hex for role in entity.roles]))
        roles = self._session.scalars(stmt).all()

        return UserModel(**asdict(entity), roles=roles)

    async def __model_to_entity(self, model: UserModel) -> UserEntity:
        return UserEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            tenant_id=GenericUUID(model.tenant_id.hex) if model.tenant_id else None,
            created_by_id=GenericUUID(model.created_by_id.hex) if model.created_by_id else None,
            roles=[
                RoleEntity(
                    id=GenericUUID(role.id.hex),
                    module_item_permission_names=[
                        permission_link.name for permission_link in role.permission_links
                    ],
                )
                for role in model.active_roles
            ],
        )
