from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..events import UserCreatedEvent, UserPermissionChangedEvent
from ..value_objects import AlarmLevel, UserProfile


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str = field(metadata={"description": "使用者帳號"})
    profile: UserProfile = field(metadata={"description": "使用者個人資料"})
    two_factor: TwoFactorAuthSecret = field(metadata={"description": "使用者兩階段驗證密鑰"})
    password: str = field(metadata={"description": "使用者密碼"})
    alarm_level: AlarmLevel | None = field(default=None, metadata={"description": "使用者警報等級"})
    created_by_id: GenericUUID | None = field(
        default=None, metadata={"description": "創建使用者的使用者ID"}
    )
    role_ids: list[GenericUUID] = field(
        default_factory=list,
        repr=False,
        metadata={"description": "使用者所屬角色ID列表"},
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

    def assign_roles(self, correlation_id: GenericUUID, role_ids: list[GenericUUID]) -> None:
        self.role_ids = role_ids
        self.register_event(
            UserPermissionChangedEvent(
                correlation_id=correlation_id,
                aggregate_id=self.id,
                aggregate_type=self.__class__.__name__,
                event_type=UserPermissionChangedEvent.__name__,
                message="使用者權限已變更",
            )
        )

    @staticmethod
    def create(
        account: str,
        name: str,
        email: str,
        two_factor: str,
        password: str,
        role_ids: list[GenericUUID],
        correlation_id: GenericUUID,
    ) -> "User":
        user = User(
            account=account,
            profile=UserProfile(
                name=name,
                email=email,
            ),
            two_factor=TwoFactorAuthSecret(secret=two_factor),
            password=password,
            role_ids=role_ids,
        )
        user.register_event(
            UserCreatedEvent(
                correlation_id=correlation_id,
                aggregate_id=user.id,
                aggregate_type=User.__name__,
                event_type=UserCreatedEvent.__name__,
                is_async=True,
            )
        )
        return user
