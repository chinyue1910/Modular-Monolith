from dataclasses import dataclass, field

from src.modules.authentication.application.providers import OAuth2Provider
from src.modules.shared.domain.value_objects import FileObject
from src.modules.notification.application import notification_module
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import LineBotRepository
from ...domain.services import AccessPolicyService
from ..providers import LineBotAPIProvider


@dataclass(kw_only=True)
class UploadRichMenuImageCommand(Command):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})
    rich_menu_id: GenericUUID = field(
        metadata={"description": "The ID of the rich menu to upload image for"}
    )
    rich_menu_image: FileObject = field(
        metadata={"description": "The image file for the rich menu"}
    )


@notification_module.add_command_handler(UploadRichMenuImageCommand)
async def upload_rich_menu_image(
    command: UploadRichMenuImageCommand,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    line_bot_api_provider: LineBotAPIProvider,
    line_bot_repository: LineBotRepository,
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

    if rich_menu.image:
        raise ApplicationException("Rich Menu 已經有設定圖片", status_code=400)

    await line_bot_api_provider.upload_rich_menu_image(
        line_bot=line_bot, rich_menu=rich_menu, rich_menu_image=command.rich_menu_image
    )

    line_bot.add_rich_menu_image(rich_menu, command.rich_menu_image.filename)
    await line_bot_repository.persist(line_bot)
