from dataclasses import asdict

from sqlalchemy import select

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import SoftDeleteMixin
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import User as UserEntity
from ....domain.repositories import UserRepository
from ...models import User as UserModel


class SqlAlchemyUserRepository(UserRepository, SqlAlchemyGenericRepository[UserEntity, UserModel]):
    orm_model = UserModel
    
    async def get_by_account(self, account: str, skip_filter: bool = False) -> UserEntity | None:
        stmt = (
            select(UserModel)
            .where(UserModel.account == account)
            .execution_options(skip_filter=skip_filter and issubclass(UserModel, SoftDeleteMixin))
        )
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    async def __entity_to_model(self, entity: UserEntity) -> UserModel:
        return UserModel(**asdict(entity))

    async def __model_to_entity(self, model: UserModel) -> UserEntity:
        return UserEntity(id=GenericUUID(model.id.hex), account=model.account, email=model.email)
