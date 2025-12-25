from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..events import UserCreatedEvent, UserPermissionChangedEvent
from ..value_objects import AlarmLevel, UserProfile


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str = field(metadata={"description": "User account"})
    profile: UserProfile = field(metadata={"description": "User profile information"})
    two_factor: TwoFactorAuthSecret = field(
        metadata={"description": "Two-factor authentication secret"}
    )
    password: str = field(metadata={"description": "Hashed user password"})
    alarm_level: AlarmLevel | None = field(
        default=None, metadata={"description": "User alarm level"}
    )
    created_by_id: GenericUUID | None = field(
        default=None, metadata={"description": "ID of the user who created this user"}
    )
    role_ids: list[GenericUUID] = field(
        default_factory=list,
        repr=False,
        metadata={"description": "List of role IDs assigned to the user"},
    )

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
        self.register_event(
            UserPermissionChangedEvent(
                aggregate_id=self.id,
                aggregate_type=self.__class__.__name__,
                event_type=UserPermissionChangedEvent.__name__,
            )
        )

    @staticmethod
    def create(
        account: str,
        name: str,
        email: str,
        two_factor: str,
        password: str,
        created_by_id: GenericUUID,
        role_ids: list[GenericUUID],
    ) -> "User":
        user = User(
            account=account,
            profile=UserProfile(
                name=name,
                email=email,
            ),
            two_factor=TwoFactorAuthSecret(secret=two_factor),
            password=password,
            created_by_id=created_by_id,
            role_ids=role_ids,
        )
        user.register_event(
            UserCreatedEvent(
                aggregate_id=user.id,
                aggregate_type=User.__name__,
                event_type=UserCreatedEvent.__name__,
            )
        )
        return user
