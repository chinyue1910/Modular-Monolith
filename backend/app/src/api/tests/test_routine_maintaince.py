import random
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import AsyncContextManager, ContextManager
from datetime import datetime, timedelta
import pytest
from faker import Faker
from httpx import AsyncClient
from src.modules.iot_infra.application.commands import (
    CreateDeviceCommand,
    CreateGatewayCommand,
    CreateSensorTagCommand,
    CreatePlantCommand,
)
from src.modules.work_order.application.commands import CreateMaintenanceRuleCommand
from src.modules.iot_infra.application.dtos import PlantDto, DeviceDto
from src.modules.iot_infra.application.queries import (
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
    GetPlantDevicesQuery,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext
from src.modules.work_order.domain.value_objects import (
    WorkOrderStatus,
    WorkOrderType,
    RecurrenceType,
    IntervalUnit,
    EndRuleType,
)
from src.modules.work_order.application.queries import GetPlantWorkOrdersQuery

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_routine_maintaince(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
) -> PlantDto:
    async with create_transaction_context("root") as ctx:
        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city()
        )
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

        topic_prefix = f"{setup_plant_for_routine_maintaince.plant_uid}/{random.randint(1, 100)}"

        create_gateway_command = CreateGatewayCommand(
            client_id=faker.uuid4(),
            name=faker.unique.city(),
            vendor=faker.company(),
            topic=f"{topic_prefix}/{random.choice(sensor_tag_attributes)}",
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
            name=faker.word(),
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
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=faker.word(),
            info=faker.word(),
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=(datetime.now() + timedelta(seconds=1)).time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=faker.word(),
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(plant_id=setup_plant_for_routine_maintaince.id)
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
            f"/routine_maintenance/work_orders?plant_id={setup_plant_for_routine_maintaince.id}&search={test_work_order.id}"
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
        "creator": "Root User",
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
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=faker.word(),
            info=faker.word(),
            work_order_type=WorkOrderType.maintenance,
            start_at=(datetime.now() + timedelta(days=1)).date(),
            dispatched_at=(datetime.now() + timedelta(days=1)).time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=faker.word(),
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
                search=create_maintenance_rule_command.info,
            )
        )

    with create_api_client("root") as client:
        response = await client.get(
            f"/routine_maintenance/work_orders?plant_id={setup_plant_for_routine_maintaince.id}&search={create_maintenance_rule_command.info}"
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 5

    actual_sorted = sorted(response.json()["items"], key=lambda x: str(x["id"]))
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
                "creator": "Root User",
                "is_overdue": False,
                "remark": create_maintenance_rule_command.remark,
            }
            for work_order in work_orders
        ],
        key=lambda x: str(x["id"]),
    )

    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_work_orders_with_date_filter_and_not_specify_date_range(
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    with create_api_client("root") as client:
        response = await client.get(
            "/routine_maintenance/work_orders?date_filter_type=dispatched_at"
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
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=faker.word(),
            info=faker.word(),
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=(datetime.now() + timedelta(seconds=1)).time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=faker.word(),
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(plant_id=setup_plant_for_routine_maintaince.id)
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
            f"/routine_maintenance/work_orders?date_filter_type=dispatched_at&start_date={create_maintenance_rule_command.start_at}&end_date={create_maintenance_rule_command.start_at}&search={test_work_order.id}"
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
        "creator": "Root User",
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
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=faker.word(),
            info=faker.word(),
            work_order_type=WorkOrderType.maintenance,
            start_at=(datetime.now() + timedelta(days=1)).date(),
            dispatched_at=(datetime.now() + timedelta(days=1)).time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=faker.word(),
            recurrence_type=RecurrenceType.interval_days,
            recurrence_period=1,
            recurrence_unit=IntervalUnit.days,
            end_rule_type=EndRuleType.times,
            end_rule_value=5,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(plant_id=setup_plant_for_routine_maintaince.id)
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
            f"/routine_maintenance/work_orders?date_filter_type=dispatched_at&start_date={create_maintenance_rule_command.start_at}&end_date={create_maintenance_rule_command.start_at}&search={create_maintenance_rule_command.info}"
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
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
        "creator": "Root User",
        "is_overdue": False,
        "remark": create_maintenance_rule_command.remark,
    }


@pytest.mark.asyncio
async def test_get_work_order_with_invalid_id(
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    with create_api_client("root") as client:
        response = await client.get(f"/routine_maintenance/work_orders/{GenericUUID.next_id()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_single_work_order(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_routine_maintaince: PlantDto,
    setup_device_for_routine_maintaince: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=faker.word(),
            info=faker.word(),
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=(datetime.now() + timedelta(seconds=1)).time(),
            device_id=setup_device_for_routine_maintaince.id,
            remark=faker.word(),
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(plant_id=setup_plant_for_routine_maintaince.id)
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
