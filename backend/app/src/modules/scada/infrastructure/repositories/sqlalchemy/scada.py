from dataclasses import asdict
from typing import overload

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Scada as ScadaEntity
from ....domain.repositories import ScadaRepository
from ....domain.value_objects import PlantId
from ...models import Scada as ScadaModel


class SqlAlchemyScadaRepository(ScadaRepository, SqlAlchemyGenericRepository[ScadaModel]):
    def __init__(self, session: Session):
        super().__init__(session, ScadaModel)

    @overload
    async def get_by_plant_id(
        self, plant_id: PlantId, page: None = None, size: None = None
    ) -> list[ScadaEntity]: ...

    @overload
    async def get_by_plant_id(
        self, plant_id: PlantId, page: int = 1, size: int = 10
    ) -> tuple[int, list[ScadaEntity]]: ...

    async def get_by_plant_id(
        self, plant_id: PlantId, page: int | None = None, size: int | None = None
    ) -> list[ScadaEntity]:
        stmt = select(ScadaModel).where(ScadaModel.plant_id == plant_id)

        if page is None and size is None:
            instances = self._session.scalars(stmt).all()
            return [await self._get_entity(instance) for instance in instances]

        total, scadas = await self._paginate(stmt, page, size)
        return total, [await self._get_entity(scada) for scada in scadas]

    async def __entity_to_model(self, entity: ScadaEntity) -> ScadaModel:
        return ScadaModel(**asdict(entity))

    async def __model_to_entity(self, model: ScadaModel) -> ScadaEntity:
        return ScadaEntity(**asdict(model))
