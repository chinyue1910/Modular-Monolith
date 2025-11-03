from typing import Annotated

from fastapi import Depends

from ...application.assemblers import LineBotAssembler
from ...domain.repositories import UserRepository
from ..repositories import SqlAlchemyUserRepository


class LineBotAssemblerFactory(LineBotAssembler):
    def __init__(
        self,
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
    ):
        super().__init__(user_repository=user_repository)
