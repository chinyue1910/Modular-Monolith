from dataclasses import dataclass, field

from src.modules.notification.application import notification_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import LineBotRepository, UserRepository
from ...domain.services import AccessPolicyService


@dataclass(kw_only=True)
class UpdateLineBotPlantsCommand(Command):
    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line bot"})
    plant_ids: list[GenericUUID] = field(
        default_factory=list, metadata={"description": "List of plant IDs"}
    )


@notification_module.add_command_handler(UpdateLineBotPlantsCommand)
async def update_line_bot_plants(
    command: UpdateLineBotPlantsCommand,
    oauth2_provider: OAuth2Provider,
    line_bot_repository: LineBotRepository,
    user_repository: UserRepository,
    access_policy_service: AccessPolicyService,
):
    current_user = await oauth2_provider.get_current_user()
    user = await user_repository.get_by_id(current_user.id)
    if set(command.plant_ids) - {plant.id for plant in user.plants} if user else {}:
        raise ApplicationException(
            detail="Some plants do not belong to the current user.", status_code=400
        )

    line_bot = await access_policy_service.can_access_line_bot(
        line_bot_id=command.line_bot_id, current_user_id=current_user.id
    )

    line_bot.sync_plants(command.plant_ids)
    await line_bot_repository.persist(line_bot)
