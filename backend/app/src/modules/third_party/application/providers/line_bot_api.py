from abc import ABC, abstractmethod

from src.modules.shared.domain.value_objects import FileObject
from src.seedwork.application.providers import SingletonABCMeta

from ...domain.entities import LineBot, RichMenu
from ...domain.value_object import (
    RichMenuType,
    WebhookAccountLinkEvent,
    WebhookFollowEvent,
    WebhookMessageEvent,
    WebhookPostbackEvent,
)


class LineBotAPIProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    async def create_rich_menu(
        self, line_bot: LineBot, rich_menu_type: RichMenuType, rich_menu_setting: str
    ) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def upload_rich_menu_image(
        self, line_bot: LineBot, rich_menu: RichMenu, rich_menu_image: FileObject
    ) -> LineBot:
        raise NotImplementedError()

    @abstractmethod
    async def get_rich_menu_image(self, line_bot: LineBot, rich_menu: RichMenu) -> FileObject:
        raise NotImplementedError()

    @abstractmethod
    async def process_webhook(
        self, line_bot: LineBot, body: str, x_line_signature: str
    ) -> list[
        WebhookFollowEvent | WebhookMessageEvent | WebhookPostbackEvent | WebhookAccountLinkEvent
    ]:
        raise NotImplementedError()

    @abstractmethod
    async def toggle_rich_menu(self, line_bot: LineBot, user_id: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def reply_image_message(
        self, line_bot: LineBot, reply_token: str, image_url: str, preview_image_url: str
    ) -> None:
        raise NotImplementedError()
