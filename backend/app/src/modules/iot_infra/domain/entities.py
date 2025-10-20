from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import AggregateRoot, Entity
from src.modules.authentication.domain.value_objects import PermissionName

from .value_objects import (
    Address,
    GatewayId,
    Geolocation,
    NodeId,
    PlantId,
    RoleId,
    TagId,
    TenantId,
    UserId,
)


@dataclass(kw_only=True)
class Role(Entity[RoleId]):
    name: str
    module_item_permission_names: list[PermissionName] = field(default_factory=list, repr=False)

    def has_permission(self, permission_name: PermissionName) -> bool:
        return permission_name in self.module_item_permission_names


@dataclass(kw_only=True)
class User(AggregateRoot[UserId]):
    name: str
    tenant_id: TenantId | None = None
    created_by_id: UserId | None = None
    roles: list[Role] = field(default_factory=list, repr=False)

    def has_permission(self, permission_name: PermissionName) -> bool:
        return any(role.has_permission(permission_name) for role in self.roles)


@dataclass(kw_only=True)
class Tag(Entity[TagId]):
    name: str | None
    topic: str
    control: bool
    remark: str | None = None
    plant_uid: str
    gateway_id: GatewayId


@dataclass(kw_only=True)
class Node(AggregateRoot[NodeId]):
    name: str
    remark: str | None = None
    tag_ids: list[TagId] = field(default_factory=list, repr=False)


@dataclass(kw_only=True)
class Gateway(AggregateRoot[GatewayId]):
    name: str
    vendor: str | None = None
    description: str | None = None
    client_id: str | None = None
    ip: str | None = None


@dataclass(kw_only=True)
class Plant(AggregateRoot[PlantId]):
    plant_uid: str
    tenant_id: TenantId
    name: str
    address: Address
    location: Geolocation
    created_at: datetime = field(default_factory=datetime.now)
    created_by_id: UserId | None = None
    node_ids: list[NodeId] = field(default_factory=list, repr=False)
    role_ids: list[RoleId] = field(default_factory=list, repr=False)
    gateway_ids: list[RoleId] = field(default_factory=list, repr=False)
    remark: str | None = None
