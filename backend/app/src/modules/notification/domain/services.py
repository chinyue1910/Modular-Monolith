from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import LineBot
from .repositories import LineBotRepository


class AccessPolicyService(DomainService):
    def __init__(self, line_bot_repository: LineBotRepository):
        self._line_bot_repository: LineBotRepository = line_bot_repository

    async def can_access_line_bot(
        self, line_bot_id: GenericUUID, current_user_id: GenericUUID
    ) -> LineBot:
        line_bots = await self._line_bot_repository.get_by_user_id(current_user_id)

        if (
            line_bot := next(
                (line_bot for line_bot in line_bots if line_bot.id == line_bot_id), None
            )
        ) is None:
            raise EntityNotFoundException(
                self._line_bot_repository.__class__.__name__, entity_id=line_bot_id
            )

        return line_bot
