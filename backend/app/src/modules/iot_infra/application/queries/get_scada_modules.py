from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query

from ...domain.entities import ScadaModule
from ...domain.repositories import ScadaModuleRepository


@dataclass(kw_only=True)
class GetScadaModulesQuery(Query[list["ScadaModule"]]): ...


@iot_infra_module.handler(GetScadaModulesQuery)
async def get_scada_modules(scada_module_repository: ScadaModuleRepository) -> list[ScadaModule]:
    return await scada_module_repository.get_all()
