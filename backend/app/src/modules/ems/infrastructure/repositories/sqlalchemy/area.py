from typing import override

from sqlalchemy import select
from sqlalchemy.orm import aliased

from src.modules.iot_infra.infrastructure.models import (
    Node as NodeModel,
)
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Area as AreaEntity
from ....domain.entities import SensorTag as SensorTagEntity
from ....domain.repositories import AreaRepository


class SqlAlchemyAreaRepository(AreaRepository, SqlAlchemyGenericRepository[AreaEntity, NodeModel]):
    orm_model: type[NodeModel] = NodeModel

    @override
    async def _entity_to_model(self, entity: AreaEntity) -> NodeModel:
        if (instance := self._session.get(NodeModel, entity.id)) is None:
            raise EntityNotFoundException(
                repository_name=self.__class__.__name__, entity_id=entity.id
            )
        return instance

    @override
    async def _model_to_entity(self, model: NodeModel) -> AreaEntity:
        cte = (
            select(NodeModel)
            .where(NodeModel.id == model.id)
            .cte(name="descendants", recursive=True)
        )
        recursive = select(NodeModel).join(cte, NodeModel.parent_id == cte.c.id)
        cte = aliased(NodeModel, cte.union_all(recursive))

        stmt = select(cte).where(NodeModel.device_type.isnot(None))
        devices = self._session.scalars(stmt).all()
        return AreaEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            sensor_tags=[
                SensorTagEntity(
                    id=GenericUUID(sensor_tag.id.hex),
                    name=sensor_tag.name,
                    data_type=sensor_tag.data_type,
                )
                for device in devices
                for sensor_tag in device.sensor_tags
            ],
        )
