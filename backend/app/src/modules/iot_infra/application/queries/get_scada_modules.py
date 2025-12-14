from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query

from ...domain.repositories import ScadaModuleRepository
from ..dtos import ScadaModuleDto, ScadaModuleItemDto


@dataclass(kw_only=True)
class GetScadaModulesQuery(Query[list["ScadaModuleDto"]]): ...


@iot_infra_module.add_query_handler(GetScadaModulesQuery)
async def get_scada_modules(scada_module_repository: ScadaModuleRepository) -> list[ScadaModuleDto]:
    scada_modules = await scada_module_repository.get_all()
    return [
        ScadaModuleDto(
            id=module.id,
            en_name=module.en_name,
            zh_name=module.zh_name,
            module_items=[
                ScadaModuleItemDto(
                    id=item.id,
                    en_name=item.en_name,
                    zh_name=item.zh_name,
                    image_name=item.image_name,
                )
                for item in module.module_items
            ],
        )
        for module in scada_modules
    ]
