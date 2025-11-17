from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.services import AccessPolicyService
from ..assemblers import TagAssembler
from ..dtos import TagDto


@dataclass
class GetTagQuery(Query[TagDto]):
    tag_id: GenericUUID = field(metadata={"description": "The ID of the tag to retrieve"})


@iot_infra_module.add(GetTagQuery)
async def get_tag(
    query: GetTagQuery,
    oauth2_provider: OAuth2Provider,
    tag_assembler: TagAssembler,
    access_policy_service: AccessPolicyService,
) -> TagDto:
    current_user = await oauth2_provider.get_current_user()
    tag = await access_policy_service.can_access_tag(
        tag_id=query.tag_id, current_user_id=current_user.id
    )

    return await tag_assembler.to_dto(tag)
