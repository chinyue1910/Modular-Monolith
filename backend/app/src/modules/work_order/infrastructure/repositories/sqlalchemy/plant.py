from typing import override
from sqlalchemy import select, and_

from src.modules.iot_infra.infrastructure.models import (
    Plant as PlantModel,
)
from src.modules.identity.infrastructure.models import (
    Role as RoleModel,
    User as UserModel,
)
from src.modules.iot_infra.infrastructure.models import Node as DeviceModel
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Plant as PlantEntity, Device as DeviceEntity
from ....domain.repositories import PlantRepository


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
    async def get_by_device_id(self, device_id: GenericUUID) -> PlantEntity | None:
        stmt = select(PlantModel).where(PlantModel.nodes.any(DeviceModel.id == device_id))
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def _entity_to_model(self, entity: PlantEntity) -> PlantModel:
        stmt = select(PlantModel).where(PlantModel.id == entity.id)
        model = self._session.scalar(stmt)
        if model is None:
            raise EntityNotFoundException(
                repository_name=self.__class__.__name__, entity_id=entity.id
            )
        return model

    @override
    async def _model_to_entity(self, model: PlantModel) -> PlantEntity:
        return PlantEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            devices=[
                DeviceEntity(id=GenericUUID(node.id.hex), name=node.name)
                for node in model.nodes
                if node.is_device
            ],
        )
