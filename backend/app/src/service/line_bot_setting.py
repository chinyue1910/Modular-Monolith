import io
import mimetypes
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from linebot.v3.messaging import ApiClient, Configuration, MessagingApi, MessagingApiBlob
from linebot.v3.messaging.exceptions import ApiException
from linebot.v3.messaging.models import (
    RichMenuRequest,
    RichMenuBatchRequest,
    RichMenuBatchLinkOperation,
)

from src.database import SessionDep
from src.model.rich_menu import RichMenuType
from src.repository import (
    LineAccountRepositoryDep,
    LineBotRepositoryDep,
    PlantRepositoryDep,
    RichMenuRepositoryDep,
)
from backend.app.src.api.schemas.line_bot_setting import CreateLineBot, CreateRichMenu, UpdateLineBot
from src.utils import LogManager

if TYPE_CHECKING:
    from src.model import LineBot, RichMenu, User


@LogManager.function()
class LineBotSettingService:
    def __init__(
        self,
        session: SessionDep,
        plant_repository: PlantRepositoryDep,
        line_bot_repository: LineBotRepositoryDep,
        line_account_repository: LineAccountRepositoryDep,
        rich_menu_repository: RichMenuRepositoryDep,
    ):
        self.session = session
        self.plant_repository = plant_repository
        self.line_bot_repository = line_bot_repository
        self.line_account_repository = line_account_repository
        self.rich_menu_repository = rich_menu_repository

    async def access_check(self, line_bot_id: int, current_user: "User") -> "LineBot":
        line_bot = await self.line_bot_repository.get_by_id(line_bot_id)
        if not line_bot:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="LINE Bot 不存在")

        line_bots_enabled = await self.get_all_line_bots(current_user=current_user)
        if line_bot_id not in {line_bot.id for line_bot in line_bots_enabled}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="無權限存取此 LINE Bot"
            )

        return line_bot

    async def get_all_line_bots(self, current_user: "User") -> list["LineBot"]:
        line_bots = {
            line_bot.id: line_bot
            for role in current_user.active_roles
            for plant in role.plants
            for line_bot in plant.line_bots
        }.values()
        return line_bots

    async def create_line_bot(self, data: CreateLineBot) -> "LineBot":
        line_bot = await self.line_bot_repository.get_by_channel_id(data.channel_id)
        if line_bot:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="此 LINE Bot 已存在"
            )

        line_bot = await self.line_bot_repository.create(data.model_dump(exclude={"plant_ids"}))
        for plant_id in data.plant_ids:
            plant = await self.plant_repository.get_by_id(plant_id)
            await self.line_bot_repository.link_plant(line_bot.id, plant)

        self.session.commit()
        return line_bot

    async def get_line_bot_rich_menu_image(
        self, line_bot_id: int, rich_menu_id: int, current_user: "User"
    ) -> StreamingResponse:
        line_bot = await self.access_check(line_bot_id=line_bot_id, current_user=current_user)
        if rich_menu_id not in {rich_menu.id for rich_menu in line_bot.rich_menus}:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Rich Menu 不存在此 LINE Bot"
            )

        rich_menu = await self.rich_menu_repository.get_by_id(rich_menu_id)
        if not rich_menu:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rich Menu 不存在")

        if not rich_menu.image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Rich Menu 尚未設定圖片"
            )

        with ApiClient(
            configuration=Configuration(access_token=line_bot.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApiBlob(api_client=api_client)
            try:
                rich_menu_image = messaging_api.get_rich_menu_image(
                    rich_menu_id=rich_menu.rich_menu_id
                )

                return StreamingResponse(
                    content=io.BytesIO(rich_menu_image),
                    media_type=mimetypes.guess_type(rich_menu.image)[0],
                    headers={"Content-Disposition": f"inline; filename={rich_menu.image}"},
                )
            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status, detail=f"取得 Rich Menu 圖片錯誤: {ex.reason}"
                )

    async def update_line_bot(
        self, line_bot_id: int, data: UpdateLineBot, current_user: "User"
    ) -> "LineBot":
        line_bot = await self.access_check(line_bot_id=line_bot_id, current_user=current_user)

        await self.line_bot_repository.clear_plants(line_bot_id)

        for plant_id in data.plant_ids:
            plant = await self.plant_repository.get_by_id(plant_id)
            await self.line_bot_repository.link_plant(line_bot_id, plant)

        self.session.commit()

        return line_bot

    async def create_line_bot_rich_menu(
        self, line_bot_id: int, data: CreateRichMenu, current_user: "User"
    ) -> "RichMenu":
        line_bot = await self.access_check(line_bot_id=line_bot_id, current_user=current_user)

        with ApiClient(
            configuration=Configuration(access_token=line_bot.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)
            try:
                rich_menu_request = RichMenuRequest.from_json(data.rich_menu_setting)

                messaging_api.validate_rich_menu_object(rich_menu_request=rich_menu_request)

                response = messaging_api.create_rich_menu(rich_menu_request=rich_menu_request)

                rich_menu = await self.rich_menu_repository.create(
                    {
                        "rich_menu_id": response.rich_menu_id,
                        "rich_menu_setting": data.rich_menu_setting,
                        "rich_menu_type": data.rich_menu_type,
                        "line_bot_id": line_bot.id,
                    }
                )

                self.session.commit()

                return rich_menu

            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status, detail=f"Rich Menu 設定錯誤: {ex.reason}"
                )

    async def upload_line_bot_rich_menu_image(
        self, line_bot_id: int, rich_menu_id: int, rich_menu_image: UploadFile, current_user: "User"
    ):
        line_bot = await self.access_check(line_bot_id=line_bot_id, current_user=current_user)
        if rich_menu_id not in {rich_menu.id for rich_menu in line_bot.rich_menus}:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Rich Menu 不存在此 LINE Bot"
            )

        rich_menu = await self.rich_menu_repository.get_by_id(rich_menu_id)
        if not rich_menu:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rich Menu 不存在")

        if rich_menu.image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Rich Menu 已經有設定圖片"
            )

        with ApiClient(
            configuration=Configuration(access_token=line_bot.channel_access_token)
        ) as api_client:
            messaging_api = MessagingApi(api_client=api_client)
            messaging_api_blob = MessagingApiBlob(api_client=api_client)
            try:
                messaging_api_blob.set_rich_menu_image(
                    rich_menu_id=rich_menu.rich_menu_id,
                    body=await rich_menu_image.read(),
                    _headers={"Content-Type": rich_menu_image.content_type},
                )

                # line bot rich menu 規則中需要有圖片才能 link rich menu
                # 資料庫中判斷 rich_menu.image 是否為 None 來決定作用中的 rich menu
                deprecated_rich_menu = next(
                    (
                        deprecated_rich_menu
                        for deprecated_rich_menu in line_bot.rich_menus
                        if deprecated_rich_menu.rich_menu_type == rich_menu.rich_menu_type
                        and deprecated_rich_menu.image is not None
                    ),
                    None,
                )
                if deprecated_rich_menu:
                    messaging_api.rich_menu_batch(
                        rich_menu_batch_request=RichMenuBatchRequest(
                            operations=[
                                RichMenuBatchLinkOperation(
                                    var_from=deprecated_rich_menu.rich_menu_id,
                                    to=rich_menu.rich_menu_id,
                                )
                            ]
                        )
                    )

                    await self.rich_menu_repository.delete(deprecated_rich_menu.id)

                await self.rich_menu_repository.update(
                    rich_menu, {"image": rich_menu_image.filename}
                )

                if rich_menu.rich_menu_type == RichMenuType.DEFAULT:
                    messaging_api.set_default_rich_menu(rich_menu_id=rich_menu.rich_menu_id)

                self.session.commit()
            except ApiException as ex:
                raise HTTPException(
                    status_code=ex.status, detail=f"上傳 Rich Menu 圖片錯誤: {ex.reason}"
                )

    async def delete_line_bot(self, line_bot_id: int, current_user: "User"):
        await self.access_check(line_bot_id=line_bot_id, current_user=current_user)
        await self.line_bot_repository.delete(line_bot_id)
        self.session.commit()


LineBotSettingServiceDep = Annotated[LineBotSettingService, Depends(LineBotSettingService)]
