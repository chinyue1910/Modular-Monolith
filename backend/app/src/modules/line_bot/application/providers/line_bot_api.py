from abc import ABC, abstractmethod
from typing import BinaryIO


from src.seedwork.application.providers import SingletonABCMeta
from ...domain.entities import LineBot
from ...domain.value_object import RichMenuType


class LineBotAPIProvider(ABC, metaclass=SingletonABCMeta):
    @abstractmethod
    async def create_rich_menu(
        self, line_bot: LineBot, rich_menu_type: RichMenuType, rich_menu_setting: str
    ) -> dict:
        raise NotImplementedError()

    @abstractmethod
    async def upload_rich_menu_image(
        self, line_bot: LineBot, rich_menu_id: str, rich_menu_image: BinaryIO
    ) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def get_rich_menu_image(self, line_bot: LineBot, rich_menu_id: str) -> BinaryIO:
        raise NotImplementedError()
