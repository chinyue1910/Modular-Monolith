from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from .....shared.domain.repositories import UserRepository
from ....domain.entities import User as UserEntity
from ...models import User as UserModel


class SqlAlchemyUserRepository(UserRepository, SqlAlchemyGenericRepository[UserModel]):
    def __init__(self, session: Session):
        super().__init__(session, UserModel)

    async def get_by_account(
        self,
        account: str,
    ) -> UserEntity | None:
        stmt = select(UserModel).where(UserModel.account == account)
        instance = self._session.scalar(stmt)
        return self._get_entity(instance)

    async def __entity_to_model(self, entity: UserEntity) -> UserModel:
        return UserModel(**asdict(entity))

    async def __model_to_entity(self, model: UserModel) -> UserEntity:
        return UserEntity(**asdict(model))
