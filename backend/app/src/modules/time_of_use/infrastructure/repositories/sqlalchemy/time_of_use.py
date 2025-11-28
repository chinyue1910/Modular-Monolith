from dataclasses import asdict
from datetime import datetime, date
from sqlalchemy import select, cast, DATE, func

from ...models import TimeOfUse as TimeOfUseModel
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import TimeOfUse as TimeOfUseEntity
from ....domain.entities import Tariff as TariffEntity
from ....domain.value_objects import BasicFee
from ....domain.repositories import TimeOfUseRepository


class SqlAlchemyTimeOfUseRepository(
    TimeOfUseRepository, SqlAlchemyGenericRepository[TimeOfUseEntity, TimeOfUseModel]
):
    orm_model = TimeOfUseModel

    async def get_by_tariff_id(self, tariff_id: GenericUUID) -> TimeOfUseEntity | None:
        stmt = select(TimeOfUseModel).where(
            TimeOfUseModel.config["tariffs"].contains([{"id": str(tariff_id)}])
        )
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    async def get_by_start_date(self, start_date: date) -> TimeOfUseEntity | None:
        stmt = select(TimeOfUseModel).where(
            cast(func.json_extract_path_text(TimeOfUseModel.config, "start_date"), DATE)
            <= start_date
        )
        instance = self._session.scalars(stmt).first()
        return await self._get_entity(instance) if instance else None

    async def _entity_to_model(self, entity: TimeOfUseEntity) -> TimeOfUseModel:
        return TimeOfUseModel(
            version=entity.version,
            currency=entity.currency,
            start_date=entity.start_date,
            summer_start=entity.summer_start,
            summer_end=entity.summer_end,
            config={
                "basic_fee": asdict(entity.basic_fee),
                "tariffs": [asdict(tariff) for tariff in entity.tariffs],
            },
        )

    async def _model_to_entity(self, model: TimeOfUseModel) -> TimeOfUseEntity:
        return TimeOfUseEntity(
            id=GenericUUID(model.id.hex),
            version=model.version,
            currency=model.currency,
            start_date=model.start_date,
            summer_start=model.summer_start,
            summer_end=model.summer_end,
            basic_fee=BasicFee.load_config(model.config["basic_fee"]),
            tariffs=[TariffEntity.load_config(tariff) for tariff in model.config["tariffs"]],
        )
