from src.seedwork.domain.value_objects import CurrentUser

from ...domain.entities import Asset
from ...domain.repositories import AssetTypeRepository, CustodianRepository, PlantRepository
from ...domain.services import AccessPolicyService
from ..dtos import AssetDto, AssetTypeDto, DepositoryDto


class AssetAssembler:
    def __init__(
        self,
        asset_type_repository: AssetTypeRepository,
        custodian_repository: CustodianRepository,
        plant_repository: PlantRepository,
        access_policy_service: AccessPolicyService,
        current_user: CurrentUser,
    ) -> None:
        self._asset_type_repository: AssetTypeRepository = asset_type_repository
        self._custodian_repository: CustodianRepository = custodian_repository
        self._plant_repository: PlantRepository = plant_repository
        self._access_policy_service: AccessPolicyService = access_policy_service
        self._current_user: CurrentUser = current_user

    async def to_dto(self, asset: Asset) -> AssetDto:
        asset_type = await self._asset_type_repository.get_by_id(asset.asset_type_id)
        custodian = await self._custodian_repository.get_by_id(asset.custodian_id)
        plant = await self._plant_repository.get_by_depository_id(asset.depository.id)

        assert asset_type is not None
        assert plant is not None and plant.name is not None
        assert custodian is not None and custodian.name is not None

        can_dispose = False
        try:
            _ = await self._access_policy_service.can_dispose_asset(asset.id, self._current_user.id)
            can_dispose = True
        except Exception:
            can_dispose = False

        return AssetDto(
            id=asset.id,
            name=asset.name,
            code=asset.code,
            plant_name=plant.name,
            depository=DepositoryDto(id=asset.depository.id, name=asset.depository.name),
            custodian_name=custodian.name,
            asset_type=AssetTypeDto(id=asset_type.id, name=asset_type.name),
            vendor=asset.specification.vendor,
            model=asset.specification.model,
            manufactured_date=asset.financial_info.manufactured_date,
            useful_life=asset.financial_info.useful_life,
            purchase_date=asset.financial_info.purchase_date,
            purchase_price=asset.financial_info.purchase_price,
            longitude=asset.geolocation.longitude,
            latitude=asset.geolocation.latitude,
            serial_number=asset.specification.serial_number,
            remark=asset.remark,
            picture_ids=asset.picture_ids or [],
            status=asset.status,
            can_dispose=can_dispose,
        )
