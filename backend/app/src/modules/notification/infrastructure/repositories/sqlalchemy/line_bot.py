from typing import overload, override

from sqlalchemy import and_, select
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select
from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import LineAccount as LineAccountEntity
from ....domain.entities import LineBot as LineBotEntity
from ....domain.entities import Plant as PlantEntity
from ....domain.entities import RichMenu as RichMenuEntity
from ....domain.repositories import LineBotRepository
from ....domain.value_object import Credentials
from ...models import LineAccount as LineAccountModel
from ...models import LineBot as LineBotModel
from ...models import LineBotAccount as LineBotAccountModel
from ...models import RichMenu as RichMenuModel


class SqlAlchemyLineBotRepository(
    LineBotRepository, SqlAlchemyGenericRepository[LineBotEntity, LineBotModel]
):
    orm_model: type[LineBotModel] = LineBotModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[LineBotModel]]:
        return select(LineBotModel).options(
            selectinload(LineBotModel.plants).load_only(PlantModel.id, PlantModel.name),
            selectinload(LineBotModel.rich_menus).load_only(
                RichMenuModel.id,
                RichMenuModel.rich_menu_id,
                RichMenuModel.rich_menu_setting,
                RichMenuModel.rich_menu_type,
                RichMenuModel.image,
            ),
            selectinload(LineBotModel.line_account_links)
            .load_only(
                LineBotAccountModel.line_account_id,
                LineBotAccountModel.active,
            )
            .selectinload(LineBotAccountModel.line_account)
            .load_only(
                LineAccountModel.id,
                LineAccountModel.line_id,
                LineAccountModel.name,
                LineAccountModel.remark,
                LineAccountModel.user_id,
                LineAccountModel.created_at,
            ),
        )

    @override
    async def get_by_plant_id(self, plant_id: GenericUUID) -> list[LineBotEntity]:
        stmt = self._default_stmt.where(LineBotModel.plants.any(PlantModel.id == plant_id))
        instance = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instance]

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[LineBotEntity]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[LineBotEntity]]:
        raise NotImplementedError()

    @override
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[LineBotEntity] | tuple[int, list[LineBotEntity]]:
        stmt = self._default_stmt.join(LineBotModel.plants).where(
            PlantModel.roles.any(
                and_(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
            )
        )
        if page is not None and size is not None:
            total, instances = await self._paginate(stmt, page, size)
            entities = [await self._get_entity(instance) for instance in instances]
            return total, entities
        else:
            instances = self._session.scalars(stmt).all()
            entities = [await self._get_entity(instance) for instance in instances]
            return entities

    @override
    async def get_by_channel_id(self, channel_id: str) -> LineBotEntity | None:
        stmt = self._default_stmt.where(LineBotModel.channel_id == channel_id)
        instance = self._session.scalars(stmt).first()
        if not instance:
            return None
        return await self._get_entity(instance)

    @override
    async def _entity_to_model(self, entity: LineBotEntity) -> LineBotModel:
        stmt = select(PlantModel).where(
            PlantModel.id.in_([plant.id.hex for plant in entity.plants])
        )
        plants = self._session.scalars(stmt).all()

        if (instance := self._session.get(LineBotModel, entity.id)) is None:
            instance = LineBotModel(
                id=entity.id,
                channel_id=entity.credentials.channel_id,
                channel_name=entity.credentials.channel_name,
                channel_secret=entity.credentials.channel_secret,
                channel_access_token=entity.credentials.channel_access_token,
                verified_at=entity.verified_at,
                plants=plants,
                rich_menus=[
                    RichMenuModel(
                        id=rich_menu.id,
                        rich_menu_id=rich_menu.rich_menu_id,
                        rich_menu_setting=rich_menu.rich_menu_setting,
                        image=rich_menu.image,
                        rich_menu_type=rich_menu.rich_menu_type,
                    )
                    for rich_menu in entity.rich_menus
                ],
                line_account_links=[
                    LineBotAccountModel(
                        line_bot_id=entity.id,
                        line_account_id=line_account.id,
                        active=line_account.active,
                        line_account=LineAccountModel(
                            id=line_account.id,
                            line_id=line_account.line_id,
                            name=line_account.name,
                            active=line_account.active,
                            remark=line_account.remark,
                            user_id=line_account.user_id,
                        ),
                    )
                    for line_account in entity.line_accounts
                ],
            )
        else:
            instance.channel_id = entity.credentials.channel_id
            instance.channel_name = entity.credentials.channel_name
            instance.channel_secret = entity.credentials.channel_secret
            instance.channel_access_token = entity.credentials.channel_access_token
            instance.verified_at = entity.verified_at
            instance.plants.clear()
            instance.plants.extend(plants)
            instance.rich_menus.clear()
            instance.rich_menus.extend(
                [
                    RichMenuModel(
                        id=rich_menu.id,
                        rich_menu_id=rich_menu.rich_menu_id,
                        rich_menu_setting=rich_menu.rich_menu_setting,
                        image=rich_menu.image,
                        rich_menu_type=rich_menu.rich_menu_type,
                    )
                    for rich_menu in entity.rich_menus
                ]
            )
            instance.line_account_links.clear()
            instance.line_account_links.extend(
                [
                    LineBotAccountModel(
                        line_bot_id=entity.id,
                        line_account_id=line_account.id,
                        active=line_account.active,
                        line_account=LineAccountModel(
                            id=line_account.id,
                            line_id=line_account.line_id,
                            name=line_account.name,
                            active=line_account.active,
                            remark=line_account.remark,
                            user_id=line_account.user_id,
                        ),
                    )
                    for line_account in entity.line_accounts
                ]
            )
        return instance

    @override
    async def _model_to_entity(self, model: LineBotModel) -> LineBotEntity:
        return LineBotEntity(
            id=GenericUUID(model.id.hex),
            credentials=Credentials(
                channel_id=model.channel_id,
                channel_name=model.channel_name,
                channel_secret=model.channel_secret,
                channel_access_token=model.channel_access_token,
            ),
            verified_at=model.verified_at,
            created_by_id=GenericUUID(model.created_by_id.hex) if model.created_by_id else None,
            plants=[
                PlantEntity(id=GenericUUID(plant.id.hex), name=plant.name) for plant in model.plants
            ],
            rich_menus=[
                RichMenuEntity(
                    id=GenericUUID(rich_menu.id.hex),
                    rich_menu_id=rich_menu.rich_menu_id,
                    rich_menu_setting=rich_menu.rich_menu_setting,
                    rich_menu_type=rich_menu.rich_menu_type,
                    image=rich_menu.image,
                )
                for rich_menu in model.rich_menus
            ],
            line_accounts=[
                LineAccountEntity(
                    id=GenericUUID(line_account_link.line_account_id.hex),
                    line_id=line_account_link.line_account.line_id,
                    name=line_account_link.line_account.name,
                    active=line_account_link.active,
                    remark=line_account_link.line_account.remark,
                    user_id=GenericUUID(line_account_link.line_account.user_id.hex),
                    created_at=line_account_link.line_account.created_at,
                )
                for line_account_link in model.line_account_links
            ],
        )
