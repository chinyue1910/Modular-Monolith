from dataclasses import dataclass

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceCategory


@dataclass
class GetDeviceCategoriesQuery(Query[list[DeviceCategory]]): ...


@iot_infra_module.register_handler(GetDeviceCategoriesQuery)
async def get_device_categories() -> list[DeviceCategory]:
    return DeviceTypeRegistry.get_all_device_types()
