from typing import Annotated

from fastapi import Depends

from ...application.assemblers import RoleAssembler
from ...domain.repositories import UserRepository
from ..repositories import SqlAlchemyUserRepository


class RoleAssemblerFactory(RoleAssembler):
    def __init__(
        self,
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
    ):
        super().__init__(user_repository=user_repository)
