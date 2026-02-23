from ...domain.entities import LineBot
from ...domain.repositories import UserRepository
from ..dtos import LineBotDTO, PlantDTO, RichMenuDTO


class LineBotAssembler:
    def __init__(self, user_repository: UserRepository):
        self._user_repository: UserRepository = user_repository

    async def to_dto(self, line_bot: LineBot) -> LineBotDTO:
        creator = (
            await self._user_repository.get_by_id(line_bot.created_by_id)
            if line_bot.created_by_id
            else None
        )

        return LineBotDTO(
            id=line_bot.id,
            channel_id=line_bot.credentials.channel_id,
            channel_name=line_bot.credentials.channel_name,
            channel_secret=line_bot.credentials.channel_secret,
            channel_access_token=line_bot.credentials.channel_access_token,
            creator=creator.name if creator else None,
            plants=[
                PlantDTO(id=plant.id, name=plant.name)
                for plant in line_bot.plants
                if plant.name is not None
            ],
            rich_menus=[
                RichMenuDTO(
                    id=rich_menu.id,
                    rich_menu_id=rich_menu.rich_menu_id,
                    rich_menu_setting=rich_menu.rich_menu_setting,
                    image=rich_menu.image,
                    rich_menu_type=rich_menu.rich_menu_type,
                )
                for rich_menu in line_bot.rich_menus
            ],
            verified_at=line_bot.verified_at.strftime("%Y-%m-%d %H:%M:%S")
            if line_bot.verified_at
            else None,
        )
