from datetime import date
from typing import override

from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from src.modules.iot_infra.infrastructure.models import (
    Node as NodeModel,
)
from src.modules.iot_infra.infrastructure.models import TimeSeries as TimeSeriesModel
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import SoftDeleteMixin
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Area as AreaEntity
from ....domain.entities import SensorTag as SensorTagEntity
from ....domain.repositories import AreaRepository
from ....domain.value_objects import EnergyCumulativeDataPoint


class SqlAlchemyAreaRepository(AreaRepository, SqlAlchemyGenericRepository[AreaEntity, NodeModel]):
    orm_model: type[NodeModel] = NodeModel

    @override
    async def get_by_ids(
        self, entity_ids: list[GenericUUID], skip_filter: bool = False
    ) -> list[AreaEntity]:
        cte = (
            select(NodeModel)
            .where(NodeModel.id.in_(entity_ids))
            .cte(name="descendants", recursive=True)
        )
        recursive = select(NodeModel).join(cte, NodeModel.parent_id == cte.c.id)
        cte = aliased(NodeModel, cte.union_all(recursive))

        stmt = (
            select(cte)
            .where(NodeModel.device_type.isnot(None))
            .execution_options(skip_filter=skip_filter and issubclass(NodeModel, SoftDeleteMixin))
        )
        return [await self._get_entity(instance) for instance in self._session.scalars(stmt).all()]

    @override
    async def get_minute_data_by_sensor_tags(
        self, sensor_tag_ids: list[GenericUUID], dates: list[date]
    ) -> list[EnergyCumulativeDataPoint]:
        stmt = select(TimeSeriesModel).where(
            TimeSeriesModel.sensor_tag_id.in_(sensor_tag_ids),
            func.date(TimeSeriesModel.timestamp).in_(dates),
        )
        results = self._session.scalars(stmt).all()
        return [
            EnergyCumulativeDataPoint(timestamp=result.timestamp, value=result.value)
            for result in results
            if result.value is not None
        ]

    @override
    async def _entity_to_model(self, entity: AreaEntity) -> NodeModel:
        stmt = select(NodeModel).where(NodeModel.id == entity.id)
        model = self._session.scalar(stmt)
        if model is None:
            raise EntityNotFoundException(
                repository_name=self.__class__.__name__, entity_id=entity.id
            )
        return model

    @override
    async def _model_to_entity(self, model: NodeModel) -> AreaEntity:
        return AreaEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            area_ids=[GenericUUID(node.id.hex) for node in model.children],
            sensor_tags=[
                SensorTagEntity(
                    id=GenericUUID(sensor_tag.id.hex),
                    name=sensor_tag.name,
                    data_type=sensor_tag.data_type,
                )
                for sensor_tag in model.sensor_tags
            ],
        )
