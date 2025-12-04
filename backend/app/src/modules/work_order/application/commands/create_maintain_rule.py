from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID

from ...domain.entities import MaintainRule
from ...domain.repositories import MaintainRuleRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class CreateMaintainRuleCommand(Command):
    plant_id: GenericUUID = field(metadata={"description": "案場 ID"})
    name: str = field(metadata={"description": "維護規則名稱"})