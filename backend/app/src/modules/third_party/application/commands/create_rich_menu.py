from dataclasses import dataclass

from src.modules.third_party.application import third_party_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ...domain.value_object import RichMenuType
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class CreateRichMenuCommand(Command):
    line_bot_id: GenericUUID
    rich_menu_type: RichMenuType
    rich_menu_setting: str


@third_party_module.add(CreateRichMenuCommand)
async def create_rich_menu(
    command: CreateRichMenuCommand,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    line_bot_api_provider: LineBotAPIProvider,
):
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot_by_id(
        line_bot_id=command.line_bot_id, current_user_id=current_user.id
    )
    await line_bot_api_provider.create_rich_menu(
        line_bot=line_bot,
        rich_menu_type=command.rich_menu_type,
        rich_menu_setting=command.rich_menu_setting,
    )
