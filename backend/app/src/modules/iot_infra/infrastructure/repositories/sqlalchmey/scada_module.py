from typing import override

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import ScadaModule as ScadaModuleEntity
from ....domain.entities import ScadaModuleItem as ScadaModuleItemEntity
from ....domain.repositories import ScadaModuleRepository
from ...models import ScadaModule as ScadaModuleModel
from ...models import ScadaModuleItem as ScadaModuleItemModel


class SqlAlchemyScadaModuleRepository(
    ScadaModuleRepository, SqlAlchemyGenericRepository[ScadaModuleEntity, ScadaModuleModel]
):
    orm_model: type[ScadaModuleModel] = ScadaModuleModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[ScadaModuleModel]]:
        return select(ScadaModuleModel).options(
            selectinload(ScadaModuleModel.scada_module_items).load_only(
                ScadaModuleItemModel.id,
                ScadaModuleItemModel.item_en_name,
                ScadaModuleItemModel.item_zh_name,
                ScadaModuleItemModel.image_name,
            ),
        )

    @override
    async def _entity_to_model(self, entity: ScadaModuleEntity) -> ScadaModuleModel:
        if (instance := self._session.get(ScadaModuleModel, entity.id)) is None:
            instance = ScadaModuleModel(
                id=entity.id,
                module_en_name=entity.en_name,
                module_zh_name=entity.zh_name,
                scada_module_items=[
                    ScadaModuleItemModel(
                        id=item.id,
                        item_en_name=item.en_name,
                        item_zh_name=item.zh_name,
                        image_name=item.image_name,
                    )
                    for item in entity.module_items
                ],
            )
        else:
            instance.module_en_name = entity.en_name
            instance.module_zh_name = entity.zh_name
            instance.scada_module_items.clear()
            instance.scada_module_items.extend(
                [
                    ScadaModuleItemModel(
                        id=item.id,
                        item_en_name=item.en_name,
                        item_zh_name=item.zh_name,
                        image_name=item.image_name,
                    )
                    for item in entity.module_items
                ]
            )
        return instance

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
