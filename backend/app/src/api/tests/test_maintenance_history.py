import uuid
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from io import BytesIO
from typing import AsyncContextManager, ContextManager

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.identity.application.queries import GetCreatedRolesQuery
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
    CompleteWorkOrderCommand,
    CreateMaintenanceRuleCommand,
    StartWorkOrderCommand,
    UploadWorkOrderImageCommand,
)
from src.modules.work_order.application.queries import GetPlantWorkOrdersQuery
from src.modules.work_order.domain.value_objects import WorkOrderStatus, WorkOrderType
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_maintenance_history(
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
async def setup_device_for_maintenance_history(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_maintenance_history: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = (
            f"{setup_plant_for_maintenance_history.plant_uid}/{faker.random_int(min=1, max=100)}"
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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_maintenance_history.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_maintenance_history.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_maintenance_history.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_role_for_maintenance_history(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_maintenance_history: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            plant_ids=[setup_plant_for_maintenance_history.id],
            permissions=["maintenance_history:view_page"],
        )
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None
        return role


@pytest.fixture(scope="module")
def setup_user_for_maintenance_history(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_maintenance_history: RoleDto,
    fake_cache_provider: FakeCacheProvider,
) -> Callable[[], AsyncContextManager[TransactionContext]]:
    @asynccontextmanager
    async def _make_transaction_context() -> AsyncGenerator[TransactionContext, None]:
        async with create_transaction_context("root") as ctx:
            create_user_command = CreateUserCommand(
                account=uuid.uuid4().hex,
                name=uuid.uuid4().hex,
                email=faker.email(),
                password="a1234567",
                role_ids=[setup_role_for_maintenance_history.id],
            )
            await ctx.execute_command(create_user_command)

        async with create_transaction_context(create_user_command.account) as ctx:
            assert (
                email_verification_code := fake_cache_provider.get(
                    "email_verification:" + create_user_command.email
                )
            ) is not None
            await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))
            yield ctx

    return _make_transaction_context


@pytest.mark.asyncio
async def test_get_work_orders(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_maintenance_history: PlantDto,
    setup_device_for_maintenance_history: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.incident,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_maintenance_history.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_maintenance_history.id,
                search=create_maintenance_rule_command.info,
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

        assign_worker_command = AssignWorkOrderCommand(
            work_order_id=test_work_order_id,
            expect_completed_at=datetime.now() + timedelta(days=1),
            assignee=uuid.uuid4().hex,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(assign_worker_command)
        start_work_order_command = StartWorkOrderCommand(
            work_order_id=test_work_order_id, remark=uuid.uuid4().hex
        )
        await ctx.execute_command(start_work_order_command)
        complete_work_order_command = CompleteWorkOrderCommand(
            work_order_id=test_work_order_id, remark=uuid.uuid4().hex
        )
        await ctx.execute_command(complete_work_order_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_maintenance_history.id,
                search=create_maintenance_rule_command.info,
                is_completed=True,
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
            "/maintenance_history/work_orders",
            params={
                "plant_id": str(setup_plant_for_maintenance_history.id),
                "search": create_maintenance_rule_command.info,
            },
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_work_order_id),
        "status": WorkOrderStatus.completed.value,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_maintenance_history.name,
        "plant_name": setup_plant_for_maintenance_history.name,
        "assignee_name": assign_worker_command.assignee,
        "dispatched_at": datetime.combine(
            create_maintenance_rule_command.start_at,
            create_maintenance_rule_command.dispatched_at,
        ).strftime("%Y-%m-%d %H:%M:%S"),
        "expect_completed_at": assign_worker_command.expect_completed_at.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        if assign_worker_command.expect_completed_at
        else None,
        "created_at": test_work_order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": test_work_order.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        "completed_at": test_work_order.completed_at.strftime("%Y-%m-%d %H:%M:%S")
        if test_work_order.completed_at
        else None,
        "creator": metadata["name"],
        "remark": complete_work_order_command.remark,
    }


@pytest.mark.asyncio
async def test_get_work_order_detail(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_maintenance_history: PlantDto,
    setup_device_for_maintenance_history: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.incident,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_maintenance_history.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_maintenance_history.id,
                search=create_maintenance_rule_command.info,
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

        assign_worker_command = AssignWorkOrderCommand(
            work_order_id=test_work_order_id,
            expect_completed_at=datetime.now() + timedelta(days=1),
            assignee=uuid.uuid4().hex,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(assign_worker_command)
        start_work_order_command = StartWorkOrderCommand(
            work_order_id=test_work_order_id, remark=uuid.uuid4().hex
        )
        await ctx.execute_command(start_work_order_command)
        complete_work_order_command = CompleteWorkOrderCommand(
            work_order_id=test_work_order_id, remark=uuid.uuid4().hex
        )
        await ctx.execute_command(complete_work_order_command)

    with create_api_client("root") as client:
        response = await client.get(
            f"/maintenance_history/work_orders/{test_work_order_id}",
        )
    assert response.status_code == 200
    assert response.json() == {
        "id": str(test_work_order_id),
        "status": WorkOrderStatus.completed.value,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_maintenance_history.name,
        "plant_name": setup_plant_for_maintenance_history.name,
        "assignee_name": assign_worker_command.assignee,
        "dispatched_at": datetime.combine(
            create_maintenance_rule_command.start_at,
            create_maintenance_rule_command.dispatched_at,
        ).strftime("%Y-%m-%d %H:%M:%S"),
        "expect_completed_at": assign_worker_command.expect_completed_at.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        if assign_worker_command.expect_completed_at
        else None,
        "picture_ids": [],
        "remark": complete_work_order_command.remark,
    }


@pytest.mark.asyncio
async def test_get_work_order_image(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_maintenance_history: PlantDto,
    setup_device_for_maintenance_history: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.incident,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_maintenance_history.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_maintenance_history.id,
                work_order_type=WorkOrderType.incident,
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

        assign_worker_command = AssignWorkOrderCommand(
            work_order_id=test_work_order_id,
            expect_completed_at=datetime.now() + timedelta(days=1),
            assignee=uuid.uuid4().hex,
            remark=uuid.uuid4().hex,
            picture_ids=[upload_work_order_image_command.image_id],
        )
        await ctx.execute_command(assign_worker_command)
        start_work_order_command = StartWorkOrderCommand(
            work_order_id=test_work_order_id, remark=uuid.uuid4().hex
        )
        await ctx.execute_command(start_work_order_command)
        complete_work_order_command = CompleteWorkOrderCommand(
            work_order_id=test_work_order_id, remark=uuid.uuid4().hex
        )
        await ctx.execute_command(complete_work_order_command)

    with create_api_client("root") as client:
        response = await client.get(
            f"/maintenance_history/work_orders/{test_work_order_id}/images/{upload_work_order_image_command.image_id}"
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content == image_bytes
