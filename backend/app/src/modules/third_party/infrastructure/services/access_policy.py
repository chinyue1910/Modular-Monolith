from typing import Annotated

from fastapi import Depends

from ...domain.repositories import LineBotRepository
from ...domain.services import AccessPolicyService
from ..repositories import SqlAlchemyLineBotRepository


class AccessPolicy(AccessPolicyService):
    def __init__(
        self,
        line_bot_repository: Annotated[LineBotRepository, Depends(SqlAlchemyLineBotRepository)],
    ):
        super().__init__(line_bot_repository=line_bot_repository)
