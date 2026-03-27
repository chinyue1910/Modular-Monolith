from src.seedwork.domain.exceptions import EntityNotFoundException, DomainException
from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

from .entities import Depository, Plant, Custodian, Asset
from .repositories import PlantRepository, CustodianRepository, AssetRepository


class AccessPolicyService(DomainService):
    def __init__(
        self,
        plant_repository: PlantRepository,
        custodian_repository: CustodianRepository,
        asset_repository: AssetRepository,
    ):
        self._plant_repository: PlantRepository = plant_repository
        self._custodian_repository: CustodianRepository = custodian_repository
        self._asset_repository: AssetRepository = asset_repository

    async def can_access_plant(self, plant_id: GenericUUID, current_user_id: GenericUUID) -> Plant:
        plants = await self._plant_repository.get_by_user_id(current_user_id)

        if (plant := next((plant for plant in plants if plant.id == plant_id), None)) is None:
            raise EntityNotFoundException(
                self._plant_repository.__class__.__name__, entity_id=plant_id
            )

        return plant

    async def can_access_depository(
        self, depository_id: GenericUUID, current_user_id: GenericUUID
    ) -> Depository:
        plants = await self._plant_repository.get_by_user_id(current_user_id)

        if (
            depository := next(
                (
                    depository
                    for plant in plants
                    for depository in plant.depositories
                    if depository.id == depository_id
                ),
                None,
            )
        ) is None:
            raise EntityNotFoundException(
                self._plant_repository.__class__.__name__, entity_id=depository_id
            )

        return depository

    async def can_access_custodian(
        self, custodian_id: GenericUUID, current_user_id: GenericUUID
    ) -> Custodian:
        custodians = await self._custodian_repository.get_descendants(current_user_id)

        if (
            custodian := next(
                (custodian for custodian in custodians if custodian.id == custodian_id), None
            )
        ) is None:
            raise EntityNotFoundException(
                self._custodian_repository.__class__.__name__, entity_id=custodian_id
            )

        return custodian

    async def can_access_asset(self, asset_id: GenericUUID, current_user_id: GenericUUID) -> Asset:
        if (asset := await self._asset_repository.get_by_id(asset_id)) is None:
            raise EntityNotFoundException(
                self._asset_repository.__class__.__name__, entity_id=asset_id
            )

        _ = await self.can_access_depository(asset.depository.id, current_user_id)

        return asset

    async def can_dispose_asset(self, asset_id: GenericUUID, current_user_id: GenericUUID) -> Asset:
        custodians = await self._custodian_repository.get_descendants(current_user_id)

        asset = await self.can_access_asset(asset_id, current_user_id)

        if not any((custodian for custodian in custodians if custodian.id == asset.custodian_id)):
            raise DomainException("無權限異動資產。", 403)

        return asset
