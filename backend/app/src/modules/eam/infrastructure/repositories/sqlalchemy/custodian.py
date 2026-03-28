from typing import override

from sqlalchemy import select
from sqlalchemy.orm import aliased, selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import RolePermission as RolePermissionModel
from src.modules.identity.infrastructure.models import User as CustodianModel
from src.modules.iot_infra.infrastructure.models import Node as NodeModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Custodian as CustodianEntity
from ....domain.repositories import CustodianRepository


class SqlAlchemyCustodianRepository(
    CustodianRepository, SqlAlchemyGenericRepository[CustodianEntity, CustodianModel]
):
    orm_model: type[CustodianModel] = CustodianModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[CustodianModel]]:
        return select(CustodianModel).options(
            selectinload(CustodianModel.roles)
            .load_only(RoleModel.id, RoleModel.active)
            .selectinload(RoleModel.permission_links)
            .load_only(RolePermissionModel.name)
        )

    @override
    async def get_descendants(
        self, custodian_id: GenericUUID, plant_id: GenericUUID | None = None
    ) -> list[CustodianEntity]:
        cte = (
            select(CustodianModel)
            .where(CustodianModel.id == custodian_id)
            .cte(name="descendants", recursive=True)
        )
        recursive = select(CustodianModel).join(cte, CustodianModel.created_by_id == cte.c.id)
        cte = aliased(CustodianModel, cte.union_all(recursive))

        stmt = select(cte).options(
            selectinload(cte.roles)
            .load_only(RoleModel.id, RoleModel.active)
            .selectinload(RoleModel.permission_links)
            .load_only(RolePermissionModel.name)
        )

        if plant_id:
            stmt = stmt.join(CustodianModel.roles).where(
                RoleModel.active.is_(True), RoleModel.plants.any(PlantModel.id == plant_id)
            )

        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[CustodianEntity]:
        stmt = self._default_stmt.join(CustodianModel.roles).where(
            RoleModel.active.is_(True), RoleModel.plants.any(PlantModel.id == plant_id)
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_depository_id(self, depository_id: GenericUUID) -> list[CustodianEntity]:
        stmt = (
            self._default_stmt.join(CustodianModel.roles)
            .join(RoleModel.plants)
            .where(RoleModel.active.is_(True), PlantModel.nodes.any(NodeModel.id == depository_id))
        )
        instances = self._session.scalars(stmt).unique().all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: CustodianEntity) -> CustodianModel:
        if (instance := self._session.get(CustodianModel, entity.id)) is None:
            raise EntityNotFoundException(self.__class__.__name__, entity_id=entity.id)
        return instance

    @override
    async def _model_to_entity(self, model: CustodianModel) -> CustodianEntity:
        return CustodianEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            permissions=[
                permission_link.name
                for role in model.active_roles
                for permission_link in role.permission_links
            ],
        )
