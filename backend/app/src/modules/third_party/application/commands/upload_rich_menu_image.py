from dataclasses import dataclass
from typing import BinaryIO

from src.modules.third_party.application import third_party_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class UploadRichMenuImageCommand(Command):
    line_bot_id: GenericUUID
    rich_menu_id: str
    rich_menu_image: BinaryIO


@third_party_module.handler(UploadRichMenuImageCommand)
async def upload_rich_menu_image(
    command: UploadRichMenuImageCommand,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    line_bot_api_provider: LineBotAPIProvider,
):
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=command.line_bot_id, current_user_id=current_user.id
    )
    await line_bot_api_provider.upload_rich_menu_image(
        line_bot=line_bot,
        rich_menu_id=command.rich_menu_id,
        rich_menu_image=command.rich_menu_image,
    )
