from dataclasses import dataclass, field
from datetime import datetime
from ipaddress import IPv4Address

from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID

from .rules import RoleMustBeCreatedByCurrentUserRule
from .events import UserCreatedEvent
from .value_objects import AlarmLevel, UserProfile, TwoFactorAuthSecret, RoleScope


@dataclass(kw_only=True)
class Scada(Entity):
    name: str | None = None


@dataclass(kw_only=True)
class Plant(AggregateRoot):
    name: str | None = None
    scadas: list[Scada] = field(default_factory=list, repr=False)


@dataclass(kw_only=True)
class Role(AggregateRoot):
    name: str
    active: bool
    created_by_id: GenericUUID | None = None
    module_item_permission_names: list[str] = field(default_factory=list, repr=False)
    scope: RoleScope

    def change_name(self, new_name: str) -> None:
        self.name = new_name

    def activate(self) -> None:
        self.active = True

    def deactivate(self) -> None:
        self.active = False

    def assign_permissions(self, permissions: list[str]) -> None:
        self.module_item_permission_names = permissions

    def assign_scope(self, plant_ids: list[GenericUUID], scada_ids: list[GenericUUID]) -> None:
        self.scope = RoleScope(
            plant_ids=plant_ids,
            scadas=[Scada(id=scada_id) for scada_id in scada_ids],
        )

    @staticmethod
    def create(
        name: str,
        active: bool,
        permissions: list[str],
        plant_ids: list[GenericUUID],
        scada_ids: list[GenericUUID],
    ) -> "Role":
        return Role(
            id=GenericUUID.next_id(),
            name=name,
            active=active,
            module_item_permission_names=permissions,
            scope=RoleScope(
                plant_ids=plant_ids,
                scadas=[Scada(id=scada_id) for scada_id in scada_ids],
            ),
        )


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str
    profile: UserProfile
    password: str
    two_factor: TwoFactorAuthSecret
    tenant_id: GenericUUID | None = None
    verified_at: datetime | None = None
    alarm_level: AlarmLevel | None = None
    created_by_id: GenericUUID | None = None
    role_ids: list[GenericUUID] = field(default_factory=list, repr=False)
    created_role_ids: list[GenericUUID] = field(default_factory=list, repr=False)

    @property
    def is_verified(self) -> bool:
        return self.verified_at is not None

    @property
    def first_login(self) -> bool:
        return self.profile.ip is None

    def change_password(self, hashed_password: str) -> None:
        self.password = hashed_password

    def change_profile(self, name: str, email: str) -> None:
        self.profile = UserProfile(name=name, email=email, ip=self.profile.ip)

    def change_alarm_level(self, alarm_level: AlarmLevel | None) -> None:
        self.alarm_level = alarm_level

    def assign_roles(
        self, role_ids: list[GenericUUID], created_role_ids: list[GenericUUID]
    ) -> None:
        self.check_rule(
            RoleMustBeCreatedByCurrentUserRule(role_ids=role_ids, created_role_ids=created_role_ids)
        )
        self.role_ids = role_ids

    def verify_email(self) -> None:
        self.verified_at = datetime.now()

    def verify_two_factor(self, ip: IPv4Address) -> None:
        self.profile = UserProfile(name=self.profile.name, email=self.profile.email, ip=ip)

    @staticmethod
    def create(
        account: str,
        name: str,
        email: str,
        two_factor: str,
        password: str,
        tenant_id: GenericUUID,
    ) -> "User":
        user = User(
            id=GenericUUID.next_id(),
            account=account,
            profile=UserProfile(
                name=name,
                email=email,
            ),
            two_factor=TwoFactorAuthSecret(secret=two_factor),
            password=password,
            tenant_id=tenant_id,
        )
        user.register_event(UserCreatedEvent(email=email, two_factor=two_factor))
        return user
