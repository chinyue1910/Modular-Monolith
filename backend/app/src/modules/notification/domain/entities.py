from dataclasses import dataclass, field
from datetime import datetime

from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.domain.exceptions import DomainException

from .value_object import Credentials, RichMenuType


@dataclass(kw_only=True)
class RichMenu(Entity):
    rich_menu_id: str = field(metadata={"description": "The ID of the rich menu"})
    rich_menu_setting: str = field(metadata={"description": "The setting of the rich menu"})
    image: str | None = field(default=None, metadata={"description": "The image of the rich menu"})
    rich_menu_type: RichMenuType | None = field(
        default=None, metadata={"description": "The type of the rich menu"}
    )


@dataclass(kw_only=True)
class Plant(Entity):
    name: str | None = field(default=None, metadata={"description": "The name of the plant"})


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str = field(metadata={"description": "The account of the user"})
    name: str = field(metadata={"description": "The name of the user"})
    email: str = field(metadata={"description": "The email of the user"})
    password: str = field(metadata={"description": "The hashed password of the user"})
    two_factor: TwoFactorAuthSecret = field(
        metadata={"description": "The two-factor authentication secret of the user"}
    )
    verified_at: datetime | None = field(
        default=None, metadata={"description": "The verification timestamp"}
    )
    plants: list[Plant] = field(
        default_factory=list, metadata={"description": "The plants of the user"}
    )

    @property
    def is_root(self) -> bool:
        return self.name.lower() == "root"

    @property
    def is_verified(self) -> bool:
        return self.verified_at is not None


@dataclass(kw_only=True)
class LineAccount(Entity):
    line_id: str = field(metadata={"description": "The Line ID of the account"})
    name: str = field(metadata={"description": "The name of the Line account"})
    active: bool = field(default=True, metadata={"description": "Whether the account is active"})
    remark: str | None = field(
        default=None, metadata={"description": "The remark for the Line account"}
    )
    user_id: GenericUUID = field(metadata={"description": "The ID of the associated user"})
    created_at: datetime | None = field(
        default=None, metadata={"description": "The creation timestamp"}
    )


@dataclass(kw_only=True)
class LineBot(AggregateRoot):
    credentials: Credentials = field(metadata={"description": "The credentials of the Line Bot"})
    verified_at: datetime | None = field(
        default=None, metadata={"description": "The verification timestamp"}
    )
    created_by_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the user who created the Line Bot"}
    )
    plants: list[Plant] = field(
        default_factory=list, metadata={"description": "The plants associated with the Line Bot"}
    )
    rich_menus: list[RichMenu] = field(
        default_factory=list,
        metadata={"description": "The rich menus associated with the Line Bot"},
    )
    line_accounts: list[LineAccount] = field(
        default_factory=list,
        metadata={"description": "The line accounts associated with the Line Bot"},
    )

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
