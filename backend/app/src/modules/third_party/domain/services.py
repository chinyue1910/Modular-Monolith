from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import LineBot
from .repositories import LineBotRepository
from .rules import LineBotMustBeAccessibleByCurrentUserRule


class AccessPolicyService(DomainService):
    def __init__(self, line_bot_repository: LineBotRepository):
        self._line_bot_repository = line_bot_repository

    async def can_access_line_bot_by_id(
        self, line_bot_id: GenericUUID, current_user_id: GenericUUID
    ) -> LineBot:
        line_bots = await self._line_bot_repository.get_by_user_id(current_user_id)
        self.check_rule(
            LineBotMustBeAccessibleByCurrentUserRule(
                line_bot_id=line_bot_id,
                line_bot_ids=[line_bot.id for line_bot in line_bots],
            )
        )

        line_bot = next((line_bot for line_bot in line_bots if line_bot.id == line_bot_id), None)
        if not line_bot:
            raise EntityNotFoundException(self._line_bot_repository, id=line_bot_id)

        return line_bot

    async def can_access_line_bot_by_channel_id(
        self, channel_id: str, current_user_id: GenericUUID
    ) -> LineBot:
        line_bots = await self._line_bot_repository.get_by_user_id(current_user_id)
        line_bot = next(
            (line_bot for line_bot in line_bots if line_bot.credentials.channel_id == channel_id),
            None,
        )
        if not line_bot:
            raise EntityNotFoundException(self._line_bot_repository, channel_id=channel_id)

        return line_bot
