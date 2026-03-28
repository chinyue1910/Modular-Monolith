from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.iot_infra.infrastructure.models import Scada as ScadaModel
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Plant as PlantEntity
from ....domain.entities import Role as RoleEntity
from ....domain.entities import Scada as ScadaEntity
from ....domain.repositories import RoleRepository
from ....domain.value_objects import RoleScope
from ...models import Role as RoleModel
from ...models import RolePermission as RolePermissionModel
from ...models import User as UserModel


class SqlAlchemyRoleRepository(RoleRepository, SqlAlchemyGenericRepository[RoleEntity, RoleModel]):
    orm_model: type[RoleModel] = RoleModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[RoleModel]]:
        return select(RoleModel).options(
            selectinload(RoleModel.permission_links).load_only(RolePermissionModel.name),
            selectinload(RoleModel.plants).load_only(PlantModel.id, PlantModel.name),
            selectinload(RoleModel.scadas).load_only(
                ScadaModel.id, ScadaModel.name, ScadaModel.plant_id
            ),
        )

    @overload
    async def get_by_creator_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[RoleEntity]:
        raise NotImplementedError()

    @overload
    async def get_by_creator_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[RoleEntity]]:
        raise NotImplementedError()

    @override
    async def get_by_creator_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[RoleEntity] | tuple[int, list[RoleEntity]]:
        stmt = self._default_stmt.where(RoleModel.created_by_id == user_id)

        if page is not None and size is not None:
            total, roles = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(role) for role in roles]

        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_user_id(self, user_id: GenericUUID) -> list[RoleEntity]:
        stmt = self._default_stmt.where(RoleModel.users.any(UserModel.id == user_id))
        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: RoleEntity) -> RoleModel:
        stmt = select(PlantModel).where(
            PlantModel.id.in_([plant.id for plant in entity.scope.plants])
        )
        plants = self._session.scalars(stmt).unique().all()
        stmt = select(ScadaModel).where(
            ScadaModel.id.in_([scada.id for scada in entity.scope.scadas])
        )
        scadas = self._session.scalars(stmt).unique().all()

        if (instance := self._session.get(RoleModel, entity.id)) is None:
            instance = RoleModel(
                id=entity.id,
                name=entity.name,
                active=entity.active,
                permission_links=[
                    RolePermissionModel(role_id=entity.id, name=permission_name)
                    for permission_name in entity.scope.permissions
                ],
                plants=plants,
                scadas=scadas,
            )
        else:
            instance.name = entity.name
            instance.active = entity.active
            instance.permission_links.clear()
            instance.permission_links = [
                RolePermissionModel(role_id=entity.id, name=permission_name)
                for permission_name in entity.scope.permissions
            ]
            instance.plants.clear()
            instance.plants.extend(plants)
            instance.scadas.clear()
            instance.scadas.extend(scadas)

        return instance

    @override
    async def _model_to_entity(self, model: RoleModel) -> RoleEntity:
        return RoleEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            active=model.active,
            created_by_id=GenericUUID(model.created_by_id.hex) if model.created_by_id else None,
            scope=RoleScope(
                permissions=[permission_link.name for permission_link in model.permission_links],
                plants=[
                    PlantEntity(id=GenericUUID(plant.id.hex), name=plant.name)
                    for plant in model.plants
                ],
                scadas=[
                    ScadaEntity(
                        id=GenericUUID(scada.id.hex),
                        name=scada.name,
                        plant_id=GenericUUID(scada.plant_id.hex),
                    )
                    for scada in model.scadas
                ],
            ),
        )
