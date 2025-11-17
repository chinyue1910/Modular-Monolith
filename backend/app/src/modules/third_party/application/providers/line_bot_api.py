from abc import ABC, abstractmethod

from src.modules.shared.domain.value_objects import FileObject
from src.seedwork.application.providers import SingletonABCMeta

from ...domain.entities import LineBot, RichMenu


class LineBotAPIProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    async def create_rich_menu(self, line_bot: LineBot, rich_menu_setting: str) -> str:
        raise NotImplementedError()

    @abstractmethod
    async def set_rich_menu_type(
        self, line_bot: LineBot, original_rich_menu: RichMenu, new_rich_menu: RichMenu
    ) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def upload_rich_menu_image(
        self, line_bot: LineBot, rich_menu: RichMenu, rich_menu_image: FileObject
    ):
        raise NotImplementedError()

    @abstractmethod
    async def get_rich_menu_image(self, line_bot: LineBot, rich_menu: RichMenu) -> FileObject:
        raise NotImplementedError()

    @abstractmethod
    async def set_user_rich_menu(
        self, line_bot: LineBot, user_id: str, rich_menu: RichMenu
    ) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def toggle_rich_menu(self, line_bot: LineBot, user_id: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def reply_text_message(self, line_bot: LineBot, reply_token: str, text: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def reply_image_message(
        self, line_bot: LineBot, reply_token: str, image_url: str, preview_image_url: str
    ) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def reply_binding_url(self, line_bot: LineBot, user_id: str, reply_token: str, base_url: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def push_message(self, line_bot: LineBot, to: str, text: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def get_profile(self, line_bot: LineBot, user_id: str) -> str:
        raise NotImplementedError()
