from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ...domain.value_object import RichMenuType
from ..providers import LineBotAPIProvider
from ...domain.repositories import LineBotRepository


@dataclass(kw_only=True)
class UpdateRichMenuCommand(Command):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})
    rich_menu_id: GenericUUID = field(metadata={"description": "The ID of the rich menu to be set"})
    rich_menu_type: RichMenuType = field(metadata={"description": "The type of the rich menu"})


@notification_module.add_command_handler(UpdateRichMenuCommand)
async def update_rich_menu(
    command: UpdateRichMenuCommand,
    line_bot_repository: LineBotRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    line_bot_api_provider: LineBotAPIProvider,
):
    current_user = await oauth2_provider.get_current_user()
    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=command.line_bot_id, current_user_id=current_user.id
    )

    if not line_bot.is_verified:
        raise ApplicationException("Cannot create rich menu for an unverified Line Bot.")

    rich_menu = next(
        (rich_menu for rich_menu in line_bot.rich_menus if rich_menu.id == command.rich_menu_id),
        None,
    )

    if not rich_menu:
        raise ApplicationException("Rich Menu 不存在此 LINE Bot", status_code=404)

    original_rich_menu = next(
        (
            rich_menu
            for rich_menu in line_bot.rich_menus
            if rich_menu.rich_menu_type == command.rich_menu_type
        ),
        None,
    )

    if original_rich_menu:
        await line_bot_api_provider.set_rich_menu_type(
            line_bot=line_bot, original_rich_menu=original_rich_menu, new_rich_menu=rich_menu
        )

    line_bot.set_rich_menu_type(rich_menu=rich_menu, rich_menu_type=command.rich_menu_type)
    await line_bot_repository.persist(line_bot)
