import uuid
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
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
    AppendTimeSeriesCommand,
    CreateDeviceCommand,
    CreateGatewayCommand,
    CreateNodeCommand,
    CreatePlantCommand,
    CreateSensorTagCommand,
)
from src.modules.iot_infra.application.dtos import DeviceDto, PlantDto, NodeDto
from src.modules.iot_infra.application.queries import (
    GetPlantDevicesQuery,
    GetPlantNodesQuery,
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_realtime_monitor(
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
async def setup_device_for_realtime_monitor(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_realtime_monitor: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = (
            f"{setup_plant_for_realtime_monitor.plant_uid}/{faker.random_int(min=1, max=100)}"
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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_realtime_monitor.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        for sensor_tag in sensor_tags:
            for i in range(5):
                await ctx.execute_command(
                    AppendTimeSeriesCommand(
                        client_id=create_gateway_command.client_id,
                        topic=sensor_tag.topic,
                        timestamp=datetime.now().replace(hour=0, minute=0) + timedelta(minutes=i),
                        value=faker.pyint(min_value=0, max_value=100),
                    )
                )

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_realtime_monitor.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_realtime_monitor.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_node_for_realtime_monitor(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_realtime_monitor: PlantDto,
    setup_device_for_realtime_monitor: DeviceDto,
) -> NodeDto:
    async with create_transaction_context("root") as ctx:
        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_realtime_monitor.id,
            name=uuid.uuid4().hex,
            device_ids=[setup_device_for_realtime_monitor.id],
        )
        await ctx.execute_command(create_node_command)
        nodes = await ctx.execute_query(
            GetPlantNodesQuery(plant_id=setup_plant_for_realtime_monitor.id)
        )
        assert (
            node := next((node for node in nodes if node.name == create_node_command.name), None)
        ) is not None
        return node


@pytest.fixture(scope="module")
async def setup_role_for_realtime_monitor(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_realtime_monitor: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            permissions=["realtime_monitor:view_page"],
            plant_ids=[setup_plant_for_realtime_monitor.id],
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
def setup_user_for_realtime_monitor(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_realtime_monitor: RoleDto,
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
                role_ids=[setup_role_for_realtime_monitor.id],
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
async def test_get_plant_nodes(
    setup_user_for_realtime_monitor: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_realtime_monitor: PlantDto,
    setup_node_for_realtime_monitor: NodeDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_realtime_monitor() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/realtime_monitor/plants/{setup_plant_for_realtime_monitor.id}/nodes"
        )
        assert response.status_code == 200
        assert response.json() == [
            {
                "id": str(setup_node_for_realtime_monitor.id),
                "name": setup_node_for_realtime_monitor.name,
            }
        ]


@pytest.mark.asyncio
async def test_get_device_types(
    setup_user_for_realtime_monitor: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_realtime_monitor() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get("/realtime_monitor/device_types")
    assert response.status_code == 200
    assert response.json() == [
        {"en_name": device_type.en_name, "zh_name": device_type.zh_name}
        for device_type in DeviceTypeRegistry.get_all_device_types()
    ]


@pytest.mark.asyncio
async def test_get_plant_devices_status(
    setup_user_for_realtime_monitor: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_realtime_monitor: PlantDto,
    setup_device_for_realtime_monitor: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_realtime_monitor() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/realtime_monitor/plants/{setup_plant_for_realtime_monitor.id}/devices/status",
            params={"offset_minutes": 5},
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"] == [
        {
            "id": str(setup_device_for_realtime_monitor.id),
            "name": setup_device_for_realtime_monitor.name,
            "connected": (
                datetime.now().replace(second=0, microsecond=0)
                - datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            ).seconds
            // 60
            < 5,
            "device_type": setup_device_for_realtime_monitor.device_category.zh_name,
            "plant_name": setup_device_for_realtime_monitor.plant_name,
            "updated_at": setup_device_for_realtime_monitor.updated_at.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
        }
    ]


@pytest.mark.asyncio
async def test_get_device_uptime(
    setup_user_for_realtime_monitor: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_realtime_monitor: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_realtime_monitor() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/realtime_monitor/devices/{setup_device_for_realtime_monitor.id}/uptime",
            params={
                "start_date": date.today().strftime("%Y-%m-%d"),
                "end_date": date.today().strftime("%Y-%m-%d"),
            },
        )
        assert response.status_code == 200
        assert response.json()[:5] == [
            {
                "timestamp": (
                    datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                    + timedelta(minutes=i)
                ).strftime("%Y-%m-%d %H:%M:%S"),
                "connected": True,
            }
            for i in range(5)
        ]
