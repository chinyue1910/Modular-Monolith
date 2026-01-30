import random
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import Any, AsyncContextManager, ContextManager

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.modules.iot_infra.application.commands import (
    CreateGatewayCommand,
    CreatePlantCommand,
    CreateSensorTagCommand,
)
from src.modules.iot_infra.application.dtos import PlantDto, GatewayDto
from src.modules.iot_infra.application.queries import GetPlantGatewaysQuery, GetPlantsQuery
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_gateway_setting(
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
async def setup_role_for_gateway_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_gateway_setting: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=[
                "gateway_setting:view_page",
                "gateway_setting:update_gateway",
                "gateway_setting:delete_gateway",
            ],
            plant_ids=[setup_plant_for_gateway_setting.id],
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
def setup_user_for_gateway_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_gateway_setting: RoleDto,
    fake_cache_provider: FakeCacheProvider,
) -> Callable[[], AsyncContextManager[TransactionContext]]:
    @asynccontextmanager
    async def _make_transaction_context() -> AsyncGenerator[TransactionContext, None]:
        test_account = faker.user_name()
        test_email = faker.email()
        async with create_transaction_context("root") as ctx:
            command = CreateUserCommand(
                account=test_account,
                name=faker.user_name(),
                email=test_email,
                password="a1234567",
                role_ids=[setup_role_for_gateway_setting.id],
            )
            await ctx.execute_command(command)

        async with create_transaction_context(test_account) as ctx:
            assert (
                email_verification_code := fake_cache_provider.get(
                    "email_verification:" + test_email
                )
            ) is not None
            await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))
            ctx.metadata = {"account": test_account}
            yield ctx

    return _make_transaction_context


@pytest.mark.asyncio
async def test_get_plant_gateways(
    setup_user_for_gateway_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_gateway_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    test_gateway: GatewayDto | None = None

    async with setup_user_for_gateway_setting() as ctx:
        metadata = ctx.metadata

        test_client_id = faker.uuid4()
        test_topic = f"{setup_plant_for_gateway_setting.plant_uid}/{random.randint(1, 100)}/{random.choice(list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}"

        create_gateway_command = CreateGatewayCommand(
            client_id=test_client_id,
            name=faker.unique.city(),
            vendor=faker.company(),
            topic=test_topic,
        )
        await ctx.execute_command(create_gateway_command)

        query = GetPlantGatewaysQuery(plant_id=setup_plant_for_gateway_setting.id)
        gateways = await ctx.execute_query(query)
        assert (
            test_gateway := next(
                (gateway for gateway in gateways if gateway.client_id == test_client_id), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as gateway_setting_client:
        response = await gateway_setting_client.get(
            f"/gateway_setting/plants/{setup_plant_for_gateway_setting.id}/gateways"
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_gateway.id),
        "name": test_gateway.name,
        "vendor": test_gateway.vendor,
        "description": test_gateway.description,
        "client_id": test_gateway.client_id,
    }


@pytest.mark.asyncio
async def test_get_gateway_with_invalid_id(
    setup_user_for_gateway_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_gateway_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as gateway_setting_client:
        response = await gateway_setting_client.get(
            f"/gateway_setting/gateways/{GenericUUID.next_id()}"
        )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_single_gateway(
    setup_user_for_gateway_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_gateway_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    test_gateway: GatewayDto | None = None

    async with setup_user_for_gateway_setting() as ctx:
        metadata = ctx.metadata

        test_client_id = faker.uuid4()
        test_topic = f"{setup_plant_for_gateway_setting.plant_uid}/{random.randint(1, 100)}/{random.choice(list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}"

        create_gateway_command = CreateGatewayCommand(
            client_id=test_client_id,
            name=faker.unique.city(),
            vendor=faker.company(),
            topic=test_topic,
        )
        await ctx.execute_command(create_gateway_command)

        query = GetPlantGatewaysQuery(plant_id=setup_plant_for_gateway_setting.id)
        gateways = await ctx.execute_query(query)
        assert (
            test_gateway := next(
                (gateway for gateway in gateways if gateway.client_id == test_client_id), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as gateway_setting_client:
        response = await gateway_setting_client.get(f"/gateway_setting/gateways/{test_gateway.id}")
    assert response.status_code == 200
    assert response.json() == {
        "id": str(test_gateway.id),
        "name": test_gateway.name,
        "vendor": test_gateway.vendor,
        "description": test_gateway.description,
        "client_id": test_gateway.client_id,
        "plant_id": str(test_gateway.plant_id),
        "plant_name": test_gateway.plant_name,
        "created_at": test_gateway.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


@pytest.mark.asyncio
async def test_update_gateway(
    setup_user_for_gateway_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_gateway_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    test_gateway: GatewayDto | None = None

    async with setup_user_for_gateway_setting() as ctx:
        metadata = ctx.metadata

        test_client_id = faker.uuid4()
        test_topic = f"{setup_plant_for_gateway_setting.plant_uid}/{random.randint(1, 100)}/{random.choice(list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}"

        create_gateway_command = CreateGatewayCommand(
            client_id=test_client_id,
            name=faker.unique.city(),
            vendor=faker.company(),
            topic=test_topic,
        )
        await ctx.execute_command(create_gateway_command)

        query = GetPlantGatewaysQuery(plant_id=setup_plant_for_gateway_setting.id)
        gateways = await ctx.execute_query(query)
        assert (
            test_gateway := next(
                (gateway for gateway in gateways if gateway.client_id == test_client_id), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as gateway_setting_client:
        response = await gateway_setting_client.patch(
            f"/gateway_setting/gateways/{test_gateway.id}",
            json={"description": faker.sentence()},
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_gateway_with_sensor_tag_binding(
    setup_user_for_gateway_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_gateway_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    test_gateway: GatewayDto | None = None

    async with setup_user_for_gateway_setting() as ctx:
        metadata = ctx.metadata

        test_client_id = faker.uuid4()
        test_topic = f"{setup_plant_for_gateway_setting.plant_uid}/{random.randint(1, 100)}/{random.choice(list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}"

        create_gateway_command = CreateGatewayCommand(
            client_id=test_client_id,
            name=faker.unique.city(),
            vendor=faker.company(),
            topic=test_topic,
        )
        await ctx.execute_command(create_gateway_command)

        query = GetPlantGatewaysQuery(plant_id=setup_plant_for_gateway_setting.id)
        gateways = await ctx.execute_query(query)
        assert (
            test_gateway := next(
                (gateway for gateway in gateways if gateway.client_id == test_client_id), None
            )
        ) is not None

        create_sensor_tag_command = CreateSensorTagCommand(
            client_id=test_client_id, topic=test_topic
        )
        await ctx.execute_command(create_sensor_tag_command)

    with create_api_client(metadata["account"]) as gateway_setting_client:
        response = await gateway_setting_client.delete(
            f"/gateway_setting/gateways/{test_gateway.id}"
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_delete_gateway(
    setup_user_for_gateway_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_gateway_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    test_gateway: GatewayDto | None = None

    async with setup_user_for_gateway_setting() as ctx:
        metadata = ctx.metadata

        test_client_id = faker.uuid4()
        test_topic = f"{setup_plant_for_gateway_setting.plant_uid}/{random.randint(1, 100)}/{random.choice(list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}"

        create_gateway_command = CreateGatewayCommand(
            client_id=test_client_id,
            name=faker.unique.city(),
            vendor=faker.company(),
            topic=test_topic,
        )
        await ctx.execute_command(create_gateway_command)

        query = GetPlantGatewaysQuery(plant_id=setup_plant_for_gateway_setting.id)
        gateways = await ctx.execute_query(query)
        assert (
            test_gateway := next(
                (gateway for gateway in gateways if gateway.client_id == test_client_id), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as gateway_setting_client:
        response = await gateway_setting_client.delete(
            f"/gateway_setting/gateways/{test_gateway.id}"
        )
    assert response.status_code == 204
