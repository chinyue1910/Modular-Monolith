from dataclasses import dataclass, field
from datetime import datetime

from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.domain.exceptions import DomainException

from .value_object import Credentials, RichMenuType


@dataclass(kw_only=True)
class RichMenu(Entity):
    rich_menu_id: str
    rich_menu_setting: str
    image: str | None = None
    rich_menu_type: RichMenuType | None = None


@dataclass(kw_only=True)
class Plant(Entity):
    name: str | None = None


@dataclass(kw_only=True)
class User(AggregateRoot):
    name: str
    password: str
    two_factor: TwoFactorAuthSecret
    verified_at: datetime | None = None
    plants: list[Plant] = field(default_factory=list)

    @property
    def is_root(self) -> bool:
        return self.name.lower() == "root"

    @property
    def is_verified(self) -> bool:
        return self.verified_at is not None


@dataclass(kw_only=True)
class LineAccount(Entity):
    line_id: str
    name: str
    active: bool = True
    remark: str | None = None
    user_id: GenericUUID
    created_at: datetime | None = None


@dataclass(kw_only=True)
class LineBot(AggregateRoot):
    credentials: Credentials
    verified_at: datetime | None = None
    created_by_id: GenericUUID | None = None
    plants: list[Plant] = field(default_factory=list)
    rich_menus: list[RichMenu] = field(default_factory=list)
    line_accounts: list[LineAccount] = field(default_factory=list)

    @property
    def is_verified(self) -> bool:
        return self.verified_at is not None

    @property
    def rich_menu_default(self) -> "RichMenu | None":
        return next(
            (
                rich_menu
                for rich_menu in self.rich_menus
                if rich_menu.rich_menu_type == RichMenuType.DEFAULT and rich_menu.image is not None
            ),
            None,
        )

    @property
    def rich_menu_member(self) -> "RichMenu | None":
        return next(
            (
                rich_menu
                for rich_menu in self.rich_menus
                if rich_menu.rich_menu_type == RichMenuType.MEMBER and rich_menu.image is not None
            ),
            None,
        )

    def verify(self):
        if self.verified_at is None:
            self.verified_at = datetime.now()

    def update_credentials(
        self,
        channel_id: str,
        channel_name: str,
        channel_secret: str,
        channel_access_token: str,
    ):
        if self.is_verified:
            raise DomainException(detail="Cannot update credentials of a verified Line Bot.")

        self.credentials = Credentials(
            channel_id=channel_id,
            channel_name=channel_name,
            channel_secret=channel_secret,
            channel_access_token=channel_access_token,
        )

    def sync_plants(self, plant_ids: list[GenericUUID]):
        self.plants = [Plant(id=plant_id) for plant_id in plant_ids]

    def create_rich_menu(
        self,
        rich_menu_id: str,
        rich_menu_setting: str,
    ) -> RichMenu:
        rich_menu = RichMenu(rich_menu_id=rich_menu_id, rich_menu_setting=rich_menu_setting)
        self.rich_menus.append(rich_menu)
        return rich_menu

    def set_rich_menu_type(self, rich_menu: RichMenu, rich_menu_type: RichMenuType) -> None:
        if not rich_menu.image:
            raise DomainException(detail="Cannot set rich menu type without image.")

        for existing_rich_menu in self.rich_menus:
            if existing_rich_menu.rich_menu_type == rich_menu_type:
                existing_rich_menu.rich_menu_type = None
            if existing_rich_menu.id == rich_menu.id:
                existing_rich_menu.rich_menu_type = rich_menu_type

    def remove_rich_menu(self, rich_menu: RichMenu) -> None:
        self.rich_menus = [
            existing_rich_menu
            for existing_rich_menu in self.rich_menus
            if existing_rich_menu.id != rich_menu.id
        ]

    def add_rich_menu_image(self, rich_menu: RichMenu, image_filename: str) -> None:
        for existing_rich_menu in self.rich_menus:
            if existing_rich_menu.id == rich_menu.id:
                existing_rich_menu.image = image_filename

    def create_line_account(self, line_id: str, name: str, user_id: GenericUUID) -> None:
        self.line_accounts.append(LineAccount(line_id=line_id, name=name, user_id=user_id))

    def link_line_account(self, line_account: LineAccount) -> None:
        self.line_accounts.append(
            LineAccount(
                id=line_account.id,
                line_id=line_account.line_id,
                name=line_account.name,
                active=line_account.active,
                remark=line_account.remark,
                user_id=line_account.user_id,
            )
        )

    def update_line_account(
        self,
        line_account_id: GenericUUID,
        active: bool,
        remark: str | None = None,
    ) -> None:
        for existing_line_account in self.line_accounts:
            if existing_line_account.id == line_account_id:
                existing_line_account.active = active
                existing_line_account.remark = remark

    def unlink_line_account(self, line_account_id: GenericUUID) -> None:
        self.line_accounts = [
            existing_line_account
            for existing_line_account in self.line_accounts
            if existing_line_account.id != line_account_id
        ]

    @staticmethod
    def create(
        channel_id: str,
        channel_name: str,
        channel_secret: str,
        channel_access_token: str,
        created_by_id: GenericUUID,
        plant_ids: list[GenericUUID],
    ) -> "LineBot":
        return LineBot(
            credentials=Credentials(
                channel_id=channel_id,
                channel_name=channel_name,
                channel_secret=channel_secret,
                channel_access_token=channel_access_token,
            ),
            created_by_id=created_by_id,
            plants=[Plant(id=plant_id) for plant_id in plant_ids],
        )
