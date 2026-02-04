import random
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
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
    CreateSensorTagCommand,
    CreatePlantCommand,
    CreateNodeCommand,
)
from src.modules.iot_infra.application.dtos import PlantDto, SensorTagDto
from src.modules.iot_infra.application.queries import (
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
    GetPlantDevicesQuery,
    GetPlantNodesQuery,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_device_setting(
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
async def setup_sensor_tags_for_device_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_device_setting: PlantDto,
) -> list[SensorTagDto]:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = f"{setup_plant_for_device_setting.plant_uid}/{random.randint(1, 100)}"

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

    async with create_transaction_context("root") as ctx:
        sensor_tags = await ctx.execute_query(
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_device_setting.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        return sensor_tags


@pytest.fixture(scope="module")
async def setup_role_for_device_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_device_setting: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=[
                "device_setting:view_page",
                "device_setting:create_device",
                "device_setting:update_device",
                "device_setting:delete_device",
            ],
            plant_ids=[setup_plant_for_device_setting.id],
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
def setup_user_for_device_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_device_setting: RoleDto,
    fake_cache_provider: FakeCacheProvider,
) -> Callable[[], AsyncContextManager[TransactionContext]]:
    @asynccontextmanager
    async def _make_transaction_context() -> AsyncGenerator[TransactionContext, None]:
        async with create_transaction_context("root") as ctx:
            create_user_command = CreateUserCommand(
                account=faker.user_name(),
                name=faker.user_name(),
                email=faker.email(),
                password="a1234567",
                role_ids=[setup_role_for_device_setting.id],
            )
            await ctx.execute_command(create_user_command)

        async with create_transaction_context(create_user_command.account) as ctx:
            assert (
                email_verification_code := fake_cache_provider.get(
                    "email_verification:" + create_user_command.email
                )
            ) is not None
            await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))
            ctx.metadata = {
                "account": create_user_command.account,
                "name": create_user_command.name,
            }
            yield ctx

    return _make_transaction_context


@pytest.mark.asyncio
async def test_get_plant_devices(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_user_for_device_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_device_setting: PlantDto,
    setup_sensor_tags_for_device_setting: list[SensorTagDto],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_device_setting() as ctx:
        metadata = ctx.metadata

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_device_setting.id,
            name=faker.unique.city(),
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1]
                for sensor_tag in setup_sensor_tags_for_device_setting
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_device_setting.id)
        )
        assert (
            test_device_id := next(
                (device.id for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/device_setting/plants/{setup_plant_for_device_setting.id}/devices"
        )
        assert response.status_code == 200
        assert response.json()["page"] == 1
        assert response.json()["size"] == 10
        assert response.json()["total"] == 1
        assert response.json()["items"][0] == {
            "id": str(test_device_id),
            "name": create_device_command.name,
            "device_type": DeviceTypeRegistry.get_by_type(
                create_device_command.device_type
            ).zh_name,
            "plant_id": str(setup_plant_for_device_setting.id),
            "plant_name": setup_plant_for_device_setting.name,
            "creator": metadata["name"],
        }


@pytest.mark.asyncio
async def test_get_device_with_invalid_id(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(f"/device_setting/devices/{GenericUUID.next_id()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_single_device(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_device_setting: PlantDto,
    setup_sensor_tags_for_device_setting: list[SensorTagDto],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_device_setting.id,
            name=faker.unique.city(),
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1]
                for sensor_tag in setup_sensor_tags_for_device_setting
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_device_setting.id)
        )
        assert (
            test_device_id := next(
                (device.id for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.get(f"/device_setting/devices/{test_device_id}")
    assert response.status_code == 200
    assert response.json() == {
        "id": str(test_device_id),
        "name": create_device_command.name,
        "device_type": DeviceTypeRegistry.get_by_type(create_device_command.device_type).zh_name,
        "plant_id": str(setup_plant_for_device_setting.id),
        "plant_name": setup_plant_for_device_setting.name,
        "creator": metadata["name"],
        "sensor_tags": [
            {
                "id": sensor_tag.id,
                "name": sensor_tag.name,
                "data_type": sensor_tag.data_type,
                "topic": sensor_tag.topic,
            }
            for sensor_tag in setup_sensor_tags_for_device_setting
        ],
    }


@pytest.mark.asyncio
async def test_get_device_types(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get("/device_setting/device_types")
    assert response.status_code == 200
    assert response.json() == [
        {
            "en_name": device_type.en_name,
            "zh_name": device_type.zh_name,
            "required_attributes": [
                {
                    "en_name": attribute.en_name,
                    "zh_name": attribute.zh_name,
                    "unit": attribute.unit,
                }
                for attribute in device_type.required_attributes.values()
            ],
        }
        for device_type in DeviceTypeRegistry.get_all_device_types()
    ]


@pytest.mark.asyncio
async def test_create_device_without_sensor_tag_metadata(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_device_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            f"/device_setting/plants/{setup_plant_for_device_setting.id}/devices",
            json={
                "name": faker.unique.city(),
                "device_type": DeviceTypeEnum.power_meter,
                "sensor_tag_metadata": [],
            },
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_device_with_duplicate_attribute_name(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_device_setting: PlantDto,
    setup_sensor_tags_for_device_setting: list[SensorTagDto],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            f"/device_setting/plants/{setup_plant_for_device_setting.id}/devices",
            json={
                "name": faker.unique.city(),
                "device_type": DeviceTypeEnum.power_meter,
                "sensor_tag_metadata": [
                    {
                        "sensor_tag_id": sensor_tag.id,
                        "attribute_name": sensor_tag.topic.split("/")[-1],
                    }
                    for sensor_tag in setup_sensor_tags_for_device_setting
                ]
                + [
                    {
                        "sensor_tag_id": setup_sensor_tags_for_device_setting[0].id,
                        "attribute_name": setup_sensor_tags_for_device_setting[0].topic.split("/")[
                            -1
                        ],
                    }
                ],
            },
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_device_with_missing_attribute_name(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_device_setting: PlantDto,
    setup_sensor_tags_for_device_setting: list[SensorTagDto],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            f"/device_setting/plants/{setup_plant_for_device_setting.id}/devices",
            json={
                "name": faker.unique.city(),
                "device_type": DeviceTypeEnum.power_meter,
                "sensor_tag_metadata": [
                    {
                        "sensor_tag_id": sensor_tag.id,
                        "attribute_name": sensor_tag.topic.split("/")[-1],
                    }
                    for sensor_tag in setup_sensor_tags_for_device_setting[:-1]
                ],
            },
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_device(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_device_setting: PlantDto,
    setup_sensor_tags_for_device_setting: list[SensorTagDto],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            f"/device_setting/plants/{setup_plant_for_device_setting.id}/devices",
            json={
                "name": faker.unique.city(),
                "device_type": DeviceTypeEnum.power_meter,
                "sensor_tag_metadata": [
                    {
                        "sensor_tag_id": sensor_tag.id,
                        "attribute_name": sensor_tag.topic.split("/")[-1],
                    }
                    for sensor_tag in setup_sensor_tags_for_device_setting
                ],
            },
        )
    assert response.status_code == 201
