from dataclasses import dataclass, field
from datetime import datetime

from src.modules.scada.domain.value_objects import ScadaPermission
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class LoginOutput:
    id: GenericUUID
    account: str
    name: str
    token_type: str = "bearer"
    access_token: str
    first_login: bool
    verified_at: datetime | None


@dataclass(kw_only=True)
class PermissionDto:
    operation_en_name: str
    operation_zh_name: str
    module_item_en_name: str
    module_item_zh_name: str
    module_en_name: str
    module_zh_name: str


@dataclass(kw_only=True)
class PlantDto:
    id: GenericUUID
    name: str


@dataclass(kw_only=True)
class ScadaDto:
    id: GenericUUID
    name: str
    local: ScadaPermission
    remote: ScadaPermission


@dataclass(kw_only=True)
class RoleDto:
    id: GenericUUID
    name: str
    active: bool
    created_by_id: GenericUUID | None = None
    creator: str | None = None
    permissions: list[PermissionDto] = field(default_factory=list)
    plants: list[PlantDto] = field(default_factory=list)
    scadas: list[ScadaDto] = field(default_factory=list)


@dataclass(kw_only=True)
class UserDto:
    id: GenericUUID
    account: str
    name: str
    created_by_id: GenericUUID | None = None
    tenant_id: GenericUUID | None = None
    roles: list[RoleDto] = field(default_factory=list)
    plants: list[PlantDto] = field(default_factory=list)


@dataclass(kw_only=True)
class CreateRoleScadaInput:
    id: GenericUUID
    local: ScadaPermission
    remote: ScadaPermission
