import uuid
from collections.abc import Callable
from datetime import datetime, timedelta
from io import BytesIO
from typing import AsyncContextManager, ContextManager

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeStorageProvider
from src.modules.iot_infra.application.commands import (
    CreateDeviceCommand,
    CreateGatewayCommand,
    CreatePlantCommand,
    CreateSensorTagCommand,
)
from src.modules.iot_infra.application.dtos import DeviceDto, PlantDto
from src.modules.iot_infra.application.queries import (
    GetPlantDevicesQuery,
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
)
from src.modules.shared.domain.value_objects import FileObject
from src.modules.work_order.application.commands import (
    AssignWorkOrderCommand,
    CreateMaintenanceRuleCommand,
    StartWorkOrderCommand,
    UploadWorkOrderImageCommand,
)
from src.modules.work_order.application.queries import GetPlantWorkOrdersQuery
from src.modules.work_order.domain.value_objects import (
    EndRuleType,
    IntervalUnit,
    RecurrenceType,
    WorkOrderStatus,
    WorkOrderType,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_routine_maintaince(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
) -> PlantDto:
    async with create_transaction_context("root") as ctx:
        create_plant_command = CreatePlantCommand(plant_uid=uuid.uuid4().hex, name=uuid.uuid4().hex)
        await ctx.execute_command(create_plant_command)
        plants = await ctx.execute_query(GetPlantsQuery())
        assert (
            plant := next(
                (plant for plant in plants if plant.name == create_plant_command.name), None
            )
        ) is not None

        return plant


@pytest.fixture(scope="module")
async def setup_device_for_routine_maintaince(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = (
            f"{setup_plant_for_routine_maintaince.plant_uid}/{faker.random_int(min=1, max=100)}"
        )

        create_gateway_command = CreateGatewayCommand(
            client_id=uuid.uuid4().hex,
            name=uuid.uuid4().hex,
            vendor=uuid.uuid4().hex,
            topic=f"{topic_prefix}/{faker.random_element(elements=sensor_tag_attributes)}",
        )
        await ctx.execute_command(create_gateway_command)

        for sensor_tag_attribute in sensor_tag_attributes:
            create_sensor_tag_command = CreateSensorTagCommand(
                client_id=create_gateway_command.client_id,
                topic=f"{topic_prefix}/{sensor_tag_attribute}",
            )
            await ctx.execute_command(create_sensor_tag_command)
        sensor_tags = await ctx.execute_query(
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_routine_maintaince.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_routine_maintaince.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_routine_maintaince.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.mark.asyncio
async def test_get_work_orders_with_plant_id(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order := next(
                (
                    work_order
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.get(
            "/routine_maintenance/work_orders",
            params={
                "plant_id": str(setup_plant_for_routine_maintaince.id),
                "search": str(test_work_order.id),
            },
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_work_order.id),
        "status": WorkOrderStatus.pending,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_routine_maintaince.name,
        "plant_name": setup_plant_for_routine_maintaince.name,
        "assignee_name": None,
        "dispatched_at": datetime.combine(
            create_maintenance_rule_command.start_at,
            create_maintenance_rule_command.dispatched_at,
        ).strftime("%Y-%m-%d %H:%M:%S"),
        "expect_completed_at": None,
        "created_at": test_work_order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": test_work_order.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        "approved_at": test_work_order.approved_at.strftime("%Y-%m-%d %H:%M:%S")
        if test_work_order.approved_at
        else None,
        "completed_at": None,
        "cancelled_at": None,
        "creator": metadata["name"],
        "is_overdue": False,
        "remark": create_maintenance_rule_command.remark,
    }


@pytest.mark.asyncio
async def test_get_virtual_work_orders_with_plant_id(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=(datetime.now() + timedelta(days=1)).date(),
            dispatched_at=(datetime.now() + timedelta(days=1)).time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
            recurrence_type=RecurrenceType.interval_days,
            recurrence_period=1,
            recurrence_unit=IntervalUnit.days,
            end_rule_type=EndRuleType.times,
            end_rule_value=5,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                status=[WorkOrderStatus.scheduled],
                work_order_type=WorkOrderType.maintenance,
                search=create_maintenance_rule_command.info,
            )
        )

    with create_api_client("root") as client:
        response = await client.get(
            "/routine_maintenance/work_orders",
            params={
                "plant_id": str(setup_plant_for_routine_maintaince.id),
                "search": create_maintenance_rule_command.info,
            },
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    # 由於測試並不會有 eta 延後處理問題，所以總數應為 10
    assert response.json()["total"] == 10

    actual_sorted = sorted(
        [
            item
            for item in response.json()["items"]
            if item["status"] == WorkOrderStatus.scheduled.value
        ],
        key=lambda x: str(x["id"]),
    )
    expected_sorted = sorted(
        [
            {
                "id": str(work_order.id),
                "status": WorkOrderStatus.scheduled.value,
                "info": create_maintenance_rule_command.info,
                "device_name": setup_device_for_routine_maintaince.name,
                "plant_name": setup_plant_for_routine_maintaince.name,
                "assignee_name": None,
                "dispatched_at": work_order.dispatched_at.strftime("%Y-%m-%d %H:%M:%S"),
                "expect_completed_at": None,
                "created_at": work_order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                "updated_at": work_order.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
                "approved_at": work_order.approved_at.strftime("%Y-%m-%d %H:%M:%S")
                if work_order.approved_at
                else None,
                "completed_at": None,
                "cancelled_at": None,
                "creator": metadata["name"],
                "is_overdue": False,
                "remark": create_maintenance_rule_command.remark,
            }
            for work_order in work_orders
        ],
        key=lambda x: str(x["id"]),
    )

    from src.seedwork.infrastructure.logging import logger

    logger.info(actual_sorted)
    logger.info(expected_sorted)

    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_work_orders_with_date_filter_and_not_specify_date_range(
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    with create_api_client("root") as client:
        response = await client.get(
            "/routine_maintenance/work_orders",
            params={"date_filter_type": "dispatched_at"},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_get_work_orders_with_date_filter_and_specify_date_range(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order := next(
                (
                    work_order
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.get(
            "/routine_maintenance/work_orders",
            params={
                "date_filter_type": "dispatched_at",
                "start_date": create_maintenance_rule_command.start_at.strftime("%Y-%m-%d"),
                "end_date": create_maintenance_rule_command.start_at.strftime("%Y-%m-%d"),
                "search": str(test_work_order.id),
            },
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_work_order.id),
        "status": WorkOrderStatus.pending.value,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_routine_maintaince.name,
        "plant_name": setup_plant_for_routine_maintaince.name,
        "assignee_name": None,
        "dispatched_at": datetime.combine(
            create_maintenance_rule_command.start_at,
            create_maintenance_rule_command.dispatched_at,
        ).strftime("%Y-%m-%d %H:%M:%S"),
        "expect_completed_at": None,
        "created_at": test_work_order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": test_work_order.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        "approved_at": test_work_order.approved_at.strftime("%Y-%m-%d %H:%M:%S")
        if test_work_order.approved_at
        else None,
        "completed_at": None,
        "cancelled_at": None,
        "creator": metadata["name"],
        "is_overdue": False,
        "remark": create_maintenance_rule_command.remark,
    }


@pytest.mark.asyncio
async def test_get_virtual_work_orders_with_date_filter_and_specify_date_range(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=(datetime.now() + timedelta(days=1)).date(),
            dispatched_at=(datetime.now() + timedelta(days=1)).time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
            recurrence_type=RecurrenceType.interval_days,
            recurrence_period=1,
            recurrence_unit=IntervalUnit.days,
            end_rule_type=EndRuleType.times,
            end_rule_value=5,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                status=[WorkOrderStatus.scheduled],
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order := next(
                (
                    work_order
                    for work_order in work_orders
                    if work_order.dispatched_at
                    == datetime.combine(
                        create_maintenance_rule_command.start_at,
                        create_maintenance_rule_command.dispatched_at,
                    )
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.get(
            "/routine_maintenance/work_orders",
            params={
                "date_filter_type": "dispatched_at",
                "start_date": create_maintenance_rule_command.start_at.strftime("%Y-%m-%d"),
                "end_date": create_maintenance_rule_command.start_at.strftime("%Y-%m-%d"),
                "search": create_maintenance_rule_command.info,
            },
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 2

    assert (
        item := next(
            (
                item
                for item in response.json()["items"]
                if item["status"] == WorkOrderStatus.scheduled.value
            ),
            None,
        )
    ) is not None

    assert item == {
        "id": str(test_work_order.id),
        "status": WorkOrderStatus.scheduled.value,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_routine_maintaince.name,
        "plant_name": setup_plant_for_routine_maintaince.name,
        "assignee_name": None,
        "dispatched_at": datetime.combine(
            create_maintenance_rule_command.start_at,
            create_maintenance_rule_command.dispatched_at,
        ).strftime("%Y-%m-%d %H:%M:%S"),
        "expect_completed_at": None,
        "created_at": test_work_order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": test_work_order.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        "approved_at": test_work_order.approved_at.strftime("%Y-%m-%d %H:%M:%S")
        if test_work_order.approved_at
        else None,
        "completed_at": None,
        "cancelled_at": None,
        "creator": metadata["name"],
        "is_overdue": False,
        "remark": create_maintenance_rule_command.remark,
    }


@pytest.mark.asyncio
async def test_get_work_order_detail(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order := next(
                (
                    work_order
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.get(f"/routine_maintenance/work_orders/{test_work_order.id}")
    assert response.status_code == 200
    assert response.json() == {
        "id": str(test_work_order.id),
        "status": WorkOrderStatus.pending.value,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_routine_maintaince.name,
        "plant_name": setup_plant_for_routine_maintaince.name,
        "assignee_name": None,
        "dispatched_at": datetime.combine(
            create_maintenance_rule_command.start_at,
            create_maintenance_rule_command.dispatched_at,
        ).strftime("%Y-%m-%d %H:%M:%S"),
        "expect_completed_at": None,
        "picture_ids": [],
        "remark": create_maintenance_rule_command.remark,
    }


@pytest.mark.asyncio
async def test_update_work_order(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=(datetime.now() + timedelta(days=1)).date(),
            dispatched_at=(datetime.now() + timedelta(days=1)).time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                status=[WorkOrderStatus.scheduled],
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order := next(
                (
                    work_order
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                    and work_order.status == WorkOrderStatus.scheduled
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.patch(
            f"/routine_maintenance/work_orders/{test_work_order.id}",
            json={
                "info": uuid.uuid4().hex,
                "device_id": str(setup_device_for_routine_maintaince.id),
                "dispatched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "remark": uuid.uuid4().hex,
            },
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_upload_work_order_image_invalid_content_type(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.post(
            f"/routine_maintenance/work_orders/{test_work_order_id}/images",
            files={"file": (uuid.uuid4().hex, faker.image(image_format="pdf"), "application/pdf")},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_upload_work_order_image_invalid_file_size(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.post(
            f"/routine_maintenance/work_orders/{test_work_order_id}/images",
            files={"file": (uuid.uuid4().hex, faker.binary(length=1024 * 1024 * 10), "image/jpeg")},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_upload_work_order_image(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
    fake_storage_provider: FakeStorageProvider,
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.post(
            f"/routine_maintenance/work_orders/{test_work_order_id}/images",
            files={"file": (uuid.uuid4().hex, faker.image(image_format="png"), "image/png")},
        )
    assert response.status_code == 200
    assert f"{test_work_order_id}/{response.json()}" in fake_storage_provider.files["work_order"]


@pytest.mark.asyncio
async def test_get_work_order_image(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

        image_bytes = faker.image(image_format="png")
        upload_work_order_image_command = UploadWorkOrderImageCommand(
            work_order_id=test_work_order_id,
            image_id=GenericUUID.next_id(),
            file=FileObject(
                filename=uuid.uuid4().hex,
                content_type="image/png",
                stream=BytesIO(image_bytes),
                size=len(image_bytes),
            ),
        )
        await ctx.execute_command(upload_work_order_image_command)
        assign_work_order_command = AssignWorkOrderCommand(
            work_order_id=test_work_order_id,
            picture_ids=[upload_work_order_image_command.image_id],
        )
        await ctx.execute_command(assign_work_order_command)

    with create_api_client("root") as client:
        response = await client.get(
            f"/routine_maintenance/work_orders/{test_work_order_id}/images/{upload_work_order_image_command.image_id}"
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content == image_bytes


@pytest.mark.asyncio
async def test_assign_worker(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.patch(
            f"/routine_maintenance/work_orders/{test_work_order_id}/assign_worker",
            json={
                "expect_completed_at": (datetime.now() + timedelta(days=7)).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "assignee": "受派人",
                "remark": "備註",
            },
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_start_work_order(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

        assign_work_order_command = AssignWorkOrderCommand(
            work_order_id=test_work_order_id,
            expect_completed_at=datetime.now() + timedelta(days=7),
            assignee="受派人",
            remark="備註",
        )
        await ctx.execute_command(assign_work_order_command)

    with create_api_client("root") as client:
        response = await client.post(
            f"/routine_maintenance/work_orders/{test_work_order_id}/start",
            json={"remark": "備註"},
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_complete_work_order(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

        assign_work_order_command = AssignWorkOrderCommand(
            work_order_id=test_work_order_id,
            expect_completed_at=datetime.now() + timedelta(days=7),
            assignee="受派人",
            remark="備註",
        )
        await ctx.execute_command(assign_work_order_command)

        start_work_order_command = StartWorkOrderCommand(
            work_order_id=test_work_order_id,
            remark="備註",
        )
        await ctx.execute_command(start_work_order_command)

    with create_api_client("root") as client:
        response = await client.post(
            f"/routine_maintenance/work_orders/{test_work_order_id}/complete",
            json={"remark": "備註"},
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_cancel_work_order(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_routine_maintaince.id,
                work_order_type=WorkOrderType.maintenance,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

        assign_work_order_command = AssignWorkOrderCommand(
            work_order_id=test_work_order_id,
            expect_completed_at=datetime.now() + timedelta(days=7),
            assignee="受派人",
            remark="備註",
        )
        await ctx.execute_command(assign_work_order_command)

        start_work_order_command = StartWorkOrderCommand(
            work_order_id=test_work_order_id,
            remark="備註",
        )
        await ctx.execute_command(start_work_order_command)

    with create_api_client("root") as client:
        response = await client.post(
            f"/routine_maintenance/work_orders/{test_work_order_id}/cancel",
            json={"message": "取消原因"},
        )
    assert response.status_code == 204
