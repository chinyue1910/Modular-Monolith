from dataclasses import dataclass, field
from datetime import datetime

from src.modules.shared.domain.registries import DocumentType, DocumentTypeMapper
from src.modules.shared.domain.value_objects import (
    PlantId,
    RoleId,
    ScadaId,
    ScadaPermission,
    TenantId,
    UserId,
)


@dataclass(kw_only=True)
class LoginOutput:
    id: UserId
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
    id: PlantId
    name: str


@dataclass(kw_only=True)
class DocumentDto:
    title: DocumentTypeMapper
    type: DocumentType


@dataclass(kw_only=True)
class ScadaDto:
    id: ScadaId
    name: str
    local: ScadaPermission
    remote: ScadaPermission


@dataclass(kw_only=True)
class RoleDto:
    id: RoleId
    name: str
    active: bool
    created_by_id: UserId | None = None
    creator: str | None = None
    permissions: list[PermissionDto] = field(default_factory=list)
    plants: list[PlantDto] = field(default_factory=list)
    documents: list[DocumentDto] = field(default_factory=list)
    scadas: list[ScadaDto] = field(default_factory=list)


@dataclass(kw_only=True)
class UserDto:
    id: RoleId
    account: str
    name: str
    plants: list[PlantDto] = field(default_factory=list)
    roles: list[RoleDto] = field(default_factory=list)
    created_by_id: UserId | None = None
    tenant_id: TenantId | None = None


@dataclass(kw_only=True)
class CreateRoleScadaInput:
    id: ScadaId
    local: ScadaPermission
    remote: ScadaPermission
