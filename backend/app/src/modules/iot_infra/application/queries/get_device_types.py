from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceCategory


@dataclass
class GetDeviceTypesQuery(Query[list[DeviceCategory]]): ...


@iot_infra_module.add_query_handler(GetDeviceTypesQuery)
async def get_device_types() -> list[DeviceCategory]:
    return DeviceTypeRegistry.get_all_device_types()
