from dataclasses import asdict

from ...domain.entities import Scada
from ...domain.repositories import UserRepository
from ..dtos import ScadaDto


class ScadaAssembler:
    def __init__(self, user_repository: UserRepository):
        self._user_repository = user_repository

    async def to_dto(self, scada: Scada) -> ScadaDto:
        user = (
            await self._user_repository.get_by_id(scada.created_by_id)
            if scada.created_by_id
            else None
        )
        return ScadaDto(
            **asdict(scada),
            page=scada.route.page,
            path=scada.route.path,
            creator=user.name if user else None,
        )
