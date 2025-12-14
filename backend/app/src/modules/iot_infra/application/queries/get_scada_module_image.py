from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.shared.application.providers import StorageProvider
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import ScadaModuleRepository
from src.modules.shared.domain.value_objects import FileObject


@dataclass(kw_only=True)
class GetScadaModuleImageQuery(Query[FileObject]):
    scada_module_id: GenericUUID = field(metadata={"description": "The ID of the SCADA module"})
    image_id: str = field(metadata={"description": "The ID of the image to retrieve"})


@iot_infra_module.add_query_handler(GetScadaModuleImageQuery)
async def get_scada_module_image(
    query: GetScadaModuleImageQuery,
    scada_module_repository: ScadaModuleRepository,
    storage_provider: StorageProvider,
) -> FileObject:
    scada_module = await scada_module_repository.get_by_id(query.scada_module_id)
    if not scada_module:
        raise ApplicationException(f"Scada module {query.scada_module_id} not found", 404)

    return storage_provider.get_file(
        bucket="scada", file_path=f"{scada_module.id}/{query.image_id}"
    )
