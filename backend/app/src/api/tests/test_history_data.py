import uuid
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, date
from typing import AsyncContextManager, ContextManager

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider, FakeNotifyProvider, FakeStorageProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.modules.iot_infra.application.commands import (
    AppendTimeSeriesCommand,
    CreateDeviceCommand,
    CreateGatewayCommand,
    CreatePlantCommand,
    CreateSensorTagCommand,
)
from src.modules.iot_infra.application.dtos import DeviceDto, PlantDto
from src.modules.iot_infra.application.queries import (
    GetPlantDevicesQuery,
    GetGatewayQuery,
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_history_data(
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
async def setup_device_for_history_data(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_history_data: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = (
            f"{setup_plant_for_history_data.plant_uid}/{faker.random_int(min=1, max=100)}"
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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_history_data.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_history_data.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_history_data.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_sensor_tags_raw_data_for_history_data(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_history_data: PlantDto,
    setup_device_for_history_data: DeviceDto,
) -> dict[GenericUUID, dict[datetime, float]]:
    async with create_transaction_context("root") as ctx:
        sensor_tags = await ctx.execute_query(
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_history_data.id)
        )

        filter_sensor_tags: dict[GenericUUID, dict[datetime, float]] = {
            sensor_tag.id: {
                datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                + timedelta(minutes=i): faker.pyint(min_value=0, max_value=100)
                for i in range(5)
            }
            for sensor_tag in setup_device_for_history_data.sensor_tags
        }
        for sensor_tag_id, raw_data in filter_sensor_tags.items():
            assert (
                sensor_tag := next(
                    sensor_tag for sensor_tag in sensor_tags if sensor_tag.id == sensor_tag_id
                )
            ) is not None

            gateway = await ctx.execute_query(GetGatewayQuery(sensor_tag.gateway_id))

            for timestamp, value in raw_data.items():
                await ctx.execute_command(
                    AppendTimeSeriesCommand(
                        client_id=gateway.client_id,
                        topic=sensor_tag.topic,
                        timestamp=timestamp,
                        value=value,
                    )
                )

    return filter_sensor_tags


@pytest.fixture(scope="module")
async def setup_role_for_history_data(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_history_data: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            permissions=["history_data:view_page", "history_data:export_raw_data"],
            plant_ids=[setup_plant_for_history_data.id],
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
def setup_user_for_history_data(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_history_data: RoleDto,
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
                role_ids=[setup_role_for_history_data.id],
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
async def test_get_plant_devices(
    setup_user_for_history_data: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_history_data: PlantDto,
    setup_device_for_history_data: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_history_data() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/history_data/plants/{setup_plant_for_history_data.id}/devices"
        )
        assert response.status_code == 200
        assert response.json() == [
            {
                "id": str(setup_device_for_history_data.id),
                "name": setup_device_for_history_data.name,
                "sensor_tags": [
                    {
                        "id": str(sensor_tag.id),
                        "name": sensor_tag.name,
                    }
                    for sensor_tag in setup_device_for_history_data.sensor_tags
                ],
            }
        ]


@pytest.mark.asyncio
async def test_sensor_tag_raw_data(
    setup_user_for_history_data: Callable[[], AsyncContextManager[TransactionContext]],
    setup_sensor_tags_raw_data_for_history_data: dict[GenericUUID, dict[datetime, float]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_history_data() as ctx:
        metadata = ctx.metadata

    sensor_tag_id = faker.random_element(setup_sensor_tags_raw_data_for_history_data.keys())

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/history_data/sensor_tags/{sensor_tag_id}/raw_data",
            params={
                "start_date": date.today().strftime("%Y-%m-%d"),
                "end_date": date.today().strftime("%Y-%m-%d"),
                "group_type": "minutes",
                "stat_type": "latest",
            },
        )
    assert response.status_code == 200
    assert response.json()[:5] == [
        {
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "value": value,
        }
        for timestamp, value in setup_sensor_tags_raw_data_for_history_data[sensor_tag_id].items()
    ]


@pytest.mark.asyncio
async def test_export_sensor_tag_raw_data(
    setup_user_for_history_data: Callable[[], AsyncContextManager[TransactionContext]],
    setup_sensor_tags_raw_data_for_history_data: dict[GenericUUID, dict[datetime, float]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
    fake_notify_provider: FakeNotifyProvider,
    fake_storage_provider: FakeStorageProvider,
):
    async with setup_user_for_history_data() as ctx:
        metadata = ctx.metadata

    sensor_tag_id = faker.random_element(setup_sensor_tags_raw_data_for_history_data.keys())

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            "/history_data/sensor_tags/raw_data/export",
            params={
                "sensor_tag_ids": [str(sensor_tag_id)],
                "start_date": date.today().strftime("%Y-%m-%d"),
                "end_date": date.today().strftime("%Y-%m-%d"),
            },
        )
    assert response.status_code == 204
    assert metadata["access_token"] in fake_notify_provider.sent_messages
    assert (
        f"感測器原始資料{date.today()}-{date.today()}.xlsx"
        in fake_storage_provider.files["document"]
    )
