from dataclasses import asdict

from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import (
    ScadaModule as ScadaModuleEntity,
    ScadaModuleItem as ScadaModuleItemEntity,
)
from ....domain.repositories import ScadaModuleRepository
from ...models import IotInfraScadaModule as ScadaModuleModel
from src.seedwork.domain.value_objects import GenericUUID


class SqlAlchemyScadaModuleRepository(
    ScadaModuleRepository, SqlAlchemyGenericRepository[ScadaModuleEntity, ScadaModuleModel]
):
    orm_model = ScadaModuleModel

    async def _entity_to_model(self, entity: ScadaModuleEntity) -> ScadaModuleModel:
        return ScadaModuleModel(**asdict(entity))

    async def _model_to_entity(self, model: ScadaModuleModel) -> ScadaModuleEntity:
        return ScadaModuleEntity(
            id=GenericUUID(model.id.hex),
            en_name=model.module_en_name,
            zh_name=model.module_zh_name,
            module_items=[
                ScadaModuleItemEntity(
                    id=GenericUUID(item.id.hex),
                    en_name=item.item_en_name,
                    zh_name=item.item_zh_name,
                    image_name=item.image_name,
                )
                for item in model.scada_module_items
            ],
        )
