from typing import override
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import selectinload, with_loader_criteria
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.domain.value_objects import EmissionFactorCategory
from src.modules.iot_infra.infrastructure.models import Device as DeviceModel
from src.modules.iot_infra.infrastructure.models import EmissionFactor as EmissionFactorModel
from src.modules.iot_infra.infrastructure.models import Node as NodeModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.iot_infra.infrastructure.models import SensorTag as SensorTagModel
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository
from src.seedwork.domain.value_objects import DeviceTypeEnum

from ....domain.entities import Area as AreaEntity
from ....domain.entities import (
    CarbonEmissionFactor as CarbonEmissionFactorEntity,
)
from ....domain.entities import (
    ContractedDemand as ContractedDemandEntity,
)
from ....domain.entities import (
    Plant as PlantEntity,
)
from ....domain.repositories import PlantRepository
from ...models import ContractedDemand as ContractedDemandModel


class SqlAlchemyPlantRepository(
    PlantRepository, SqlAlchemyGenericRepository[PlantEntity, PlantModel]
):
    orm_model: type[PlantModel] = PlantModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[PlantModel]]:
        return select(PlantModel).options(
            selectinload(PlantModel.nodes)
            .load_only(NodeModel.id, NodeModel.name)
            .selectinload(NodeModel.devices)
            .load_only(DeviceModel.id, DeviceModel.name),
            selectinload(PlantModel.devices)
            .load_only(DeviceModel.id, DeviceModel.name)
            .selectinload(DeviceModel.sensor_tags)
            .load_only(SensorTagModel.id),
            selectinload(PlantModel.contracted_demands).load_only(
                ContractedDemandModel.id,
                ContractedDemandModel.effective_date,
                ContractedDemandModel.demand_kw,
            ),
            selectinload(PlantModel.emission_factors).load_only(
                EmissionFactorModel.id,
                EmissionFactorModel.effective_date,
                EmissionFactorModel.factor,
                EmissionFactorModel.category,
            ),
            with_loader_criteria(
                DeviceModel, DeviceModel.device_type == DeviceTypeEnum.power_meter
            ),
            with_loader_criteria(SensorTagModel, SensorTagModel.data_type == "energy_cumulative"),
        )

    @override
    async def get_by_user_id(self, user_id: GenericUUID) -> list[PlantEntity]:
        stmt = self._default_stmt.where(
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
        def collect_sensor_tags(node: NodeModel) -> list[UUID]:
            sensor_tag_ids: list[UUID] = []
            for device in node.devices:
                sensor_tag_ids.extend([sensor_tag.id for sensor_tag in device.sensor_tags])
            for child in node.children:
                sensor_tag_ids.extend(collect_sensor_tags(child))
            return sensor_tag_ids

        return PlantEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            areas=[
                AreaEntity(
                    id=GenericUUID(device.id.hex),
                    name=device.name,
                    sensor_tag_ids=[
                        GenericUUID(sensor_tag.id.hex) for sensor_tag in device.sensor_tags
                    ],
                )
                for device in model.devices
            ]
            + [
                AreaEntity(
                    id=GenericUUID(node.id.hex),
                    name=node.name,
                    sensor_tag_ids=[
                        GenericUUID(sensor_tag_id.hex)
                        for sensor_tag_id in collect_sensor_tags(node)
                    ],
                )
                for node in model.nodes
            ],
            contracted_demands=[
                ContractedDemandEntity(
                    id=GenericUUID(contracted_demand.id.hex),
                    effective_date=contracted_demand.effective_date,
                    demand_kw=contracted_demand.demand_kw,
                )
                for contracted_demand in model.contracted_demands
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
