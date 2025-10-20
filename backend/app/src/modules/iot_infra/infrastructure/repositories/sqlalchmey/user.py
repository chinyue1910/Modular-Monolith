from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from src.seedwork.infrastructure.database import SoftDeleteMixin
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository
from src.modules.authentication.infrastructure.models import Role as RoleModel
from src.modules.authentication.infrastructure.models import User as UserModel
from src.modules.authentication.domain.value_objects import PermissionName

from ....domain.entities import Role as RoleEntity
from ....domain.entities import User as UserEntity
from ....domain.repositories import UserRepository
from ....domain.value_objects import PlantId, TenantId, UserId
from ...models import Plant as PlantModel


class SqlAlchemyUserRepository(UserRepository, SqlAlchemyGenericRepository[UserModel]):
    def __init__(self, session: Session):
        super().__init__(session, UserModel)

    async def get_by_tenant_id(
        self, entity_id: TenantId | None, skip_filter: bool = False
    ) -> list[UserEntity]:
        stmt = (
            select(UserModel)
            .where(UserModel.tenant_id == entity_id)
            .execution_options(skip_filter=skip_filter and issubclass(UserModel, SoftDeleteMixin))
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def get_by_role_plant_id(
        self, entity_id: PlantId, skip_filter: bool = False
    ) -> list[UserEntity]:
        stmt = (
            select(UserModel)
            .where(
                UserModel.roles.any(
                    RoleModel.active.is_(True), RoleModel.plants.any(PlantModel.id == entity_id)
                )
            )
            .execution_options(skip_filter=skip_filter and issubclass(UserModel, SoftDeleteMixin))
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def get_descendants(
        self,
        entity_id: UserId,
        skip_filter: bool = False,
        include_self: bool = False,
    ) -> list[UserEntity]:
        cte = (
            select(UserModel).where(UserModel.id == entity_id).cte(name="sub_users", recursive=True)
        )
        cte_alias = aliased(cte)
        recursive = select(UserModel).join(cte_alias, UserModel.created_by_id == cte_alias.c.id)
        cte = aliased(UserModel, cte.union_all(recursive))

        stmt = select(cte).execution_options(
            skip_filter=skip_filter and issubclass(UserModel, SoftDeleteMixin)
        )

        if not include_self:
            stmt = stmt.where(cte.id != entity_id)

        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    async def __entity_to_model(self, entity: UserEntity) -> UserModel:
        return UserModel(**asdict(entity))

    async def __model_to_entity(self, model: UserModel) -> UserEntity:
        return UserEntity(
            **asdict(model),
            roles=[
                RoleEntity(
                    **asdict(role),
                    module_item_permission_names=[
                        PermissionName(permission_link.name)
                        for permission_link in role.permission_links
                    ],
                )
                for role in model.active_roles
            ],
        )
