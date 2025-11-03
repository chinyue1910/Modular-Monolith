from dataclasses import asdict

from ...domain.entities import LineBot
from ...domain.repositories import UserRepository
from ..dtos import LineBotDTO


class LineBotAssembler:
    def __init__(self, user_repository: UserRepository):
        self._user_repository = user_repository

    async def to_dto(self, line_bot: LineBot) -> LineBotDTO:
        creator = (
            await self._user_repository.get_by_id(line_bot.created_by_id)
            if line_bot.created_by_id
            else None
        )

        return LineBotDTO(
            **asdict(line_bot),
            channel_id=line_bot.credentials.channel_id,
            channel_name=line_bot.credentials.channel_name,
            channel_secret=line_bot.credentials.channel_secret,
            channel_access_token=line_bot.credentials.channel_access_token,
            plant_names=[plant.name for plant in line_bot.plants if plant.name],
            creator=creator.name if creator else None,
        )
