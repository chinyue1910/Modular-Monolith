from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends

from src.modules.iot_infra.application.queries import GetPlantDevicesQuery
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, authenticate
from ..schemas.maintain_rule_check import DeviceInfo

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/devices",
    summary="取得設備列表",
    dependencies=[
        Depends(authenticate(module_item=module_item, permissions=["create_maintain_rule"]))
    ],
    response_model=list[DeviceInfo],
)
async def get_devices(application: ApplicationDep, plant_id: GenericUUID | None = None):
    query = GetPlantDevicesQuery(plant_id=plant_id)
    devices = await application.execute_query(query)
    return [DeviceInfo(**asdict(device)) for device in devices]
