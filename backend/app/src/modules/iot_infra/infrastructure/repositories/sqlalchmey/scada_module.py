from typing import override

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import (
    ScadaModule as ScadaModuleEntity,
)
from ....domain.entities import (
    ScadaModuleItem as ScadaModuleItemEntity,
)
from ....domain.repositories import ScadaModuleRepository
from ...models import ScadaModule as ScadaModuleModel
from ...models import ScadaModuleItem as ScadaModuleItemModel


class SqlAlchemyScadaModuleRepository(
    ScadaModuleRepository, SqlAlchemyGenericRepository[ScadaModuleEntity, ScadaModuleModel]
):
    orm_model: type[ScadaModuleModel] = ScadaModuleModel

    @override
    async def _entity_to_model(self, entity: ScadaModuleEntity) -> ScadaModuleModel:
        return ScadaModuleModel(
            **entity.to_dict(),
            scada_module_items=[
                ScadaModuleItemModel(**item.to_dict()) for item in entity.module_items
            ],
        )

    @override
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
