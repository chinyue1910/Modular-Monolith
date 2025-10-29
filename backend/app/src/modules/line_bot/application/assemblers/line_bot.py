from dataclasses import asdict

from ...domain.entities import LineBot
from ...domain.repositories import PlantRepository
from ..dtos import LineBotDTO


class LineBotAssembler:
    async def __init__(self, plant_repository: PlantRepository):
        self._plant_repository = plant_repository

    async def to_dto(self, line_bot: LineBot) -> LineBotDTO:
        plants = await self._plant_repository.get_by_ids(line_bot.plant_ids)

        return LineBotDTO(
            **asdict(line_bot),
            channel_id=line_bot.credentials.channel_id,
            channel_name=line_bot.credentials.channel_name,
            channel_secret=line_bot.credentials.channel_secret,
            channel_access_token=line_bot.credentials.channel_access_token,
            plant_names=[plant.name for plant in plants],
        )
