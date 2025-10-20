from ...application.assemblers import UserAssembler
from ...domain.repositories import RoleRepository
from ..repositories import SqlAlchemyRoleRepository
from typing import Annotated
from fastapi import Depends


class UserAssemblerFactory(UserAssembler):
    def __init__(
        self, role_repository: Annotated[RoleRepository, Depends(SqlAlchemyRoleRepository)]
    ):
        super().__init__(role_repository=role_repository)
