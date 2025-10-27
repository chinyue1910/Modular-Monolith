from dataclasses import dataclass
from typing import IO

from src.modules.iot_infra.application import iot_infra_module
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID
from ...domain.repositories import ScadaRepository
from ...domain.services import AccessPolicyService
from src.modules.shared.application.providers import OAuth2Provider, StorageProvider


@dataclass(kw_only=True)
class GetScadaImageQuery(Query):
    scada_id: GenericUUID
    image_id: str


@iot_infra_module.handler(GetScadaImageQuery)
async def get_scada_image(
    query: GetScadaImageQuery,
    access_policy_service: AccessPolicyService,
    oauth2_provider: OAuth2Provider,
    scada_repository: ScadaRepository,
    storage_provider: StorageProvider,
) -> IO[bytes]:
    current_user = await oauth2_provider.get_current_user()
    scada = await access_policy_service.can_access_scada(
        scada_id=query.scada_id, current_user_id=current_user.id
    )
    return storage_provider.get_file(bucket="scada", file_path=f"{scada.id}/{query.image_id}")
