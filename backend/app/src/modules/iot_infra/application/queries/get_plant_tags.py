from dataclasses import dataclass, field

from src.modules.iot_infra.application import iot_infra_module
from src.modules.authentication.application.providers import OAuth2Provider
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.value_objects import GenericUUID

from ...domain.repositories import TagRepository
from ...domain.services import AccessPolicyService
from ..assemblers import TagAssembler
from ..dtos import TagDto


@dataclass
class GetPlantTagsQuery(Query[list[TagDto]]):
    plant_id: GenericUUID | None = field(
        default=None, metadata={"description": "The ID of the plant to filter tags"}
    )


@iot_infra_module.add(GetPlantTagsQuery)
async def get_plant_tags(
    query: GetPlantTagsQuery,
    pagination: PaginationQuery | None,
    tag_repository: TagRepository,
    oauth2_provider: OAuth2Provider,
    access_policy_service: AccessPolicyService,
    tag_assembler: TagAssembler,
) -> list[TagDto] | tuple[int, list[TagDto]]:
    current_user = await oauth2_provider.get_current_user()
    plant = (
        await access_policy_service.can_access_plant(
            plant_id=query.plant_id, current_user_id=current_user.id
        )
        if query.plant_id
        else None
    )

    if pagination is None:
        tags = (
            await tag_repository.get_by_plant_uid(plant_uid=plant.plant_uid)
            if plant
            else await tag_repository.get_by_user_id(current_user.id)
        )
        return [await tag_assembler.to_dto(tag) for tag in tags]

    total, tags = (
        await tag_repository.get_by_plant_uid(
            plant.plant_uid, page=pagination.page, size=pagination.size
        )
        if plant
        else await tag_repository.get_by_user_id(
            current_user.id, page=pagination.page, size=pagination.size
        )
    )
    return total, [await tag_assembler.to_dto(tag) for tag in tags]
