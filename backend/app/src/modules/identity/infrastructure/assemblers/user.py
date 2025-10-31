from typing import Annotated

from fastapi import Depends

from ...application.assemblers import UserAssembler
from ...domain.repositories import UserRepository, RoleRepository
from ..repositories import SqlAlchemyUserRepository, SqlAlchemyRoleRepository


class UserAssemblerFactory(UserAssembler):
    def __init__(
        self,
        role_repository: Annotated[RoleRepository, Depends(SqlAlchemyRoleRepository)],
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
    ):
        super().__init__(role_repository=role_repository, user_repository=user_repository)
