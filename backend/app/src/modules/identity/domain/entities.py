from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID

from .events import UserCreatedEvent, PermissionChangedEvent
from .value_objects import AlarmLevel, UserProfile, RoleScope, TwoFactorAuthSecret


@dataclass(kw_only=True)
class Scada(Entity):
    name: str | None = None
    plant_id: GenericUUID | None = None


@dataclass(kw_only=True)
class Plant(Entity):
    name: str | None = None


@dataclass(kw_only=True)
class Role(AggregateRoot):
    name: str
    active: bool
    created_by_id: GenericUUID | None = None
    scope: RoleScope

    def change_name(self, new_name: str) -> None:
        self.name = new_name

    def activate(self) -> None:
        self.active = True

    def deactivate(self) -> None:
        self.active = False

    def assign_scope(
        self,
        permissions: list[str],
        plant_ids: list[GenericUUID],
        scada_ids: list[GenericUUID],
    ) -> None:
        self.scope = RoleScope(
            permissions=permissions,
            plants=[Plant(id=plant_id) for plant_id in plant_ids],
            scadas=[Scada(id=scada_id) for scada_id in scada_ids],
        )

    def has_permission(self, permission: str) -> bool:
        return permission in self.scope.permissions

    def attach_plant(self, plant_id: GenericUUID) -> None:
        if all(plant.id != plant_id for plant in self.scope.plants):
            self.scope = RoleScope(
                permissions=self.scope.permissions,
                plants=self.scope.plants + [Plant(id=plant_id)],
                scadas=self.scope.scadas,
            )

    @staticmethod
    def create(
        name: str,
        active: bool,
        permissions: list[str],
        plant_ids: list[GenericUUID],
        scada_ids: list[GenericUUID],
        created_by_id: GenericUUID,
    ) -> "Role":
        return Role(
            id=GenericUUID.next_id(),
            name=name,
            active=active,
            scope=RoleScope(
                permissions=permissions,
                plants=[Plant(id=plant_id) for plant_id in plant_ids],
                scadas=[Scada(id=scada_id) for scada_id in scada_ids],
            ),
            created_by_id=created_by_id,
        )


@dataclass(kw_only=True)
class Tenant(Entity):
    name: str | None = None


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str
    profile: UserProfile
    tenant: Tenant | None = None
    two_factor: TwoFactorAuthSecret
    password: str
    alarm_level: AlarmLevel | None = None
    created_by_id: GenericUUID | None = None
    role_ids: list[GenericUUID] = field(default_factory=list, repr=False)

    @property
    def first_login(self) -> bool:
        return self.profile.ip is None

    def change_password(self, hashed_password: str) -> None:
        self.password = hashed_password

    def change_profile(self, name: str, email: str) -> None:
        self.profile = UserProfile(name=name, email=email, ip=self.profile.ip)

    def change_alarm_level(self, alarm_level: AlarmLevel | None) -> None:
        self.alarm_level = alarm_level

    def assign_roles(self, role_ids: list[GenericUUID]) -> None:
        self.role_ids = role_ids
        self.register_event(PermissionChangedEvent(user_id=self.id))

    @staticmethod
    def create(
        account: str,
        name: str,
        email: str,
        two_factor: str,
        password: str,
        tenant_id: GenericUUID,
        created_by_id: GenericUUID,
        role_ids: list[GenericUUID],
    ) -> "User":
        user = User(
            id=GenericUUID.next_id(),
            account=account,
            profile=UserProfile(
                name=name,
                email=email,
            ),
            tenant=Tenant(id=tenant_id),
            two_factor=TwoFactorAuthSecret(secret=two_factor),
            password=password,
            created_by_id=created_by_id,
            role_ids=role_ids,
        )
        user.register_event(UserCreatedEvent(email=email, two_factor=two_factor))
        return user
