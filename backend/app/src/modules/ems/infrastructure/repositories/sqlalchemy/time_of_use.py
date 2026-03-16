from dataclasses import asdict
from datetime import date
from typing import Any, override

from sqlalchemy import select

from src.modules.shared.domain.value_objects import Money
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Tariff as TariffEntity
from ....domain.entities import TimeOfUse as TimeOfUseEntity
from ....domain.repositories import TimeOfUseRepository
from ....domain.value_objects import BasicFee, DemandRateConfig, EnergyRateConfig, SeasonTimeConfig
from ...models import Tariff as TariffModel
from ...models import TimeOfUse as TimeOfUseModel
from src.seedwork.infrastructure.logging import logger


class SqlAlchemyTimeOfUseRepository(
    TimeOfUseRepository, SqlAlchemyGenericRepository[TimeOfUseEntity, TimeOfUseModel]
):
    orm_model: type[TimeOfUseModel] = TimeOfUseModel

    @override
    async def get_by_tariff_id(self, tariff_id: GenericUUID) -> TimeOfUseEntity | None:
        stmt = select(TimeOfUseModel).where(TimeOfUseModel.tariffs.any(TariffModel.id == tariff_id))
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def get_by_start_date(self, start_date: date) -> TimeOfUseEntity | None:
        stmt = (
            select(TimeOfUseModel)
            .where(TimeOfUseModel.start_date <= start_date)
            .order_by(TimeOfUseModel.start_date.desc())
        )
        instance = self._session.scalars(stmt).first()
        return await self._get_entity(instance) if instance else None

    @override
    async def _entity_to_model(self, entity: TimeOfUseEntity) -> TimeOfUseModel:
        if (instance := self._session.get(TimeOfUseModel, entity.id)) is None:
            instance = TimeOfUseModel(
                id=entity.id,
                version=entity.version,
                currency=entity.currency,
                start_date=entity.start_date,
                summer_start=entity.summer_start,
                summer_end=entity.summer_end,
                tariffs=[
                    TariffModel(
                        id=tariff.id,
                        name=tariff.name,
                        config={
                            "basic_fee": tariff.basic_fee.serialize() if tariff.basic_fee else None,
                            "time_range": tariff.time_range.serialize(),
                            "energy_rate": tariff.energy_rate.serialize(),
                            "demand_rate": tariff.demand_rate.serialize(),
                        },
                    )
                    for tariff in entity.tariffs
                ],
            )
        else:
            instance.version = entity.version
            instance.currency = entity.currency
            instance.start_date = entity.start_date
            instance.summer_start = entity.summer_start
            instance.summer_end = entity.summer_end
            instance.tariffs = [
                TariffModel(
                    id=tariff.id,
                    name=tariff.name,
                    config={
                        "basic_fee": asdict(tariff.basic_fee, dict_factory=dict_factory)
                        if tariff.basic_fee
                        else None,
                        "time_range": asdict(tariff.time_range, dict_factory=dict_factory),
                        "energy_rate": asdict(tariff.energy_rate, dict_factory=dict_factory),
                        "demand_rate": asdict(tariff.demand_rate, dict_factory=dict_factory),
                    },
                )
                for tariff in entity.tariffs
            ]
        return instance

    @override
    async def _model_to_entity(self, model: TimeOfUseModel) -> TimeOfUseEntity:
        time_of_use = TimeOfUseEntity(
            id=GenericUUID(model.id.hex),
            version=model.version,
            currency=model.currency,
            start_date=model.start_date,
            summer_start=model.summer_start,
            summer_end=model.summer_end,
            tariffs=[],
        )
        time_of_use.tariffs = [
            TariffEntity(
                _is_summer=time_of_use.is_summer,
                id=GenericUUID(tariff.id.hex),
                name=tariff.name,
                basic_fee=BasicFee.load_config(model.currency, tariff.config["basic_fee"])
                if tariff.config.get("basic_fee")
                else None,
                time_range=SeasonTimeConfig.load_config(tariff.config["time_range"]),
                energy_rate=EnergyRateConfig.load_config(
                    model.currency, tariff.config["energy_rate"]
                ),
                demand_rate=DemandRateConfig.load_config(
                    model.currency, tariff.config["demand_rate"]
                ),
            )
            for tariff in model.tariffs
        ]
        return time_of_use
