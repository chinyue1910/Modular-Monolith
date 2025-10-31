from typing import Annotated

from fastapi import Depends

from ...domain.repositories import UserRepository, RoleRepository
from ...domain.services import AccessPolicyService
from ..repositories import SqlAlchemyUserRepository, SqlAlchemyRoleRepository


class AccessPolicy(AccessPolicyService):
    def __init__(
        self,
        user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)],
        role_repository: Annotated[RoleRepository, Depends(SqlAlchemyRoleRepository)],
    ):
        super().__init__(user_repository, role_repository)
