from dataclasses import dataclass, field
from datetime import datetime
from ipaddress import IPv4Address

from src.modules.shared.domain.value_objects import ScadaPermission
from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import AlarmLevel


@dataclass(kw_only=True)
class Plant(Entity):
    name: str | None = None


@dataclass(kw_only=True)
class Scada(Entity):
    name: str | None = None
    local: ScadaPermission
    remote: ScadaPermission


@dataclass(kw_only=True)
class Role(AggregateRoot):
    name: str
    active: bool
    created_by_id: GenericUUID | None = None
    module_item_permission_names: list = field(default_factory=list, repr=False)
    plants: list = field(default_factory=list, repr=False)
    documents: list = field(default_factory=list, repr=False)
    scadas: list = field(default_factory=list, repr=False)


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str
    password: str
    name: str
    ip: IPv4Address | None = None
    email: str
    two_factor: str | None = None
    tenant_id: GenericUUID
    verified_at: datetime | None = None
    alarm_level: AlarmLevel | None = None
    created_by_id: GenericUUID | None = None
    role_ids: list = field(default_factory=list, repr=False)
    created_role_ids: list = field(default_factory=list, repr=False)

    @property
    def is_verified(self) -> bool:
        return self.verified_at is not None

    @property
    def first_login(self) -> bool:
        return self.ip is None

    @property
    def is_root(self) -> bool:
        return self.account == "root"
