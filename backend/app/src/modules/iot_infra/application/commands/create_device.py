from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ...domain.entities import Node
from ...domain.repositories import NodeRepository, SensorTagRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class CreateDeviceCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "案場 ID"})
    name: str = field(metadata={"description": "裝置名稱"})
    device_type: DeviceTypeEnum = field(metadata={"description": "裝置類型"})
    sensor_tag_metadata: dict[GenericUUID, str] = field(
        metadata={"description": "關聯的感測標籤列表，鍵為感測標籤 ID，值為屬性名稱"}
    )

    def __post_init__(self):
        if not len(self.sensor_tag_metadata):
            raise ApplicationException(detail="裝置至少需要關聯一個感測標籤。", status_code=400)

        if len(self.sensor_tag_metadata) != len(set(self.sensor_tag_metadata.values())):
            raise ApplicationException(detail="關聯的感測標籤屬性名稱不可重複。", status_code=400)

        device_category = DeviceTypeRegistry.get_by_type(self.device_type)
        for required_attribute in device_category.required_attributes.keys():
            if required_attribute not in self.sensor_tag_metadata.values():
                raise ApplicationException(
                    detail=f"Device type '{self.device_type}' requires sensor tag with attribute '{required_attribute}'.",
                    status_code=400,
                )


@iot_infra_module.add(CreateDeviceCommand)
async def create_device(
    command: CreateDeviceCommand,
    node_repository: NodeRepository,
    sensor_tag_repository: SensorTagRepository,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
) -> None:
    current_user = await oauth2_provider.get_current_user()
    plant = await access_policy_service.can_access_plant(command.plant_id, current_user.id)

    sensor_tags = await sensor_tag_repository.get_by_plant_id(plant_id=plant.id)
    if set(command.sensor_tag_metadata.keys()) - {tag.id for tag in sensor_tags}:
        raise ApplicationException(
            detail="Some sensor tags do not belong to the specified plant.", status_code=400
        )

    device_node = Node.create_device_node(
        name=command.name,
        device_type=command.device_type,
        plant_id=command.plant_id,
        sensor_tag_ids=list(command.sensor_tag_metadata.keys()),
        created_by_id=current_user.id,
    )
    await node_repository.add(device_node)

    for sensor_tag in sensor_tags:
        if sensor_tag.id in command.sensor_tag_metadata:
            sensor_tag.attach_device(
                data_type=command.sensor_tag_metadata[sensor_tag.id],
            )
    await sensor_tag_repository.persist_all()
