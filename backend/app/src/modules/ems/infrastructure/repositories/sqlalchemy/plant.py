from typing import override
from sqlalchemy import select, and_

from src.modules.iot_infra.infrastructure.models import (
    Plant as PlantModel,
)
from src.modules.identity.infrastructure.models import (
    Role as RoleModel,
    User as UserModel,
)
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository
from src.modules.iot_infra.domain.value_objects import EmissionFactorCategory

from ....domain.entities import (
    Plant as PlantEntity,
    ContractedDemand as ContractedDemandEntity,
    CarbonEmissionFactor as CarbonEmissionFactorEntity,
)
from ....domain.repositories import PlantRepository

from ...models import ContractedDemand as ContractedDemandModel


class SqlAlchemyPlantRepository(
    PlantRepository, SqlAlchemyGenericRepository[PlantEntity, PlantModel]
):
    orm_model: type[PlantModel] = PlantModel

    @override
    async def get_by_user_id(self, user_id: GenericUUID) -> list[PlantEntity]:
        stmt = select(PlantModel).where(
            PlantModel.roles.any(
                and_(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
            )
        )

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: PlantEntity) -> PlantModel:
        if (instance := self._session.get(PlantModel, entity.id)) is None:
            raise EntityNotFoundException(
                repository_name=self.__class__.__name__, entity_id=entity.id
            )
        instance.contracted_demands.clear()
        instance.contracted_demands = [
            ContractedDemandModel(
                id=contracted_demand.id,
                demand_kw=contracted_demand.demand_kw,
                effective_date=contracted_demand.effective_date,
            )
            for contracted_demand in entity.contracted_demands
        ]
        return instance

    @override
    async def _model_to_entity(self, model: PlantModel) -> PlantEntity:
        return PlantEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            area_ids=[GenericUUID(node.id.hex) for node in model.nodes],
            contracted_demands=[
                ContractedDemandEntity(
                    id=GenericUUID(cd.id.hex),
                    effective_date=cd.effective_date,
                    demand_kw=cd.demand_kw,
                )
                for cd in model.contracted_demands
            ],
            carbon_emission_factors=[
                CarbonEmissionFactorEntity(
                    id=GenericUUID(emission_factor.id.hex),
                    effective_date=emission_factor.effective_date,
                    factor=emission_factor.factor,
                )
                for emission_factor in model.emission_factors
                if emission_factor.category == EmissionFactorCategory.electricity
            ],
        )
