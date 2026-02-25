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
    CreateGatewayCommand,
    CreatePlantCommand,
    CreateSensorTagCommand,
)
from src.modules.iot_infra.application.dtos import PlantDto, GatewayDto
from src.modules.iot_infra.application.queries import (
    GetPlantGatewaysQuery,
    GetPlantsQuery,
    GetPlantSensorTagsQuery,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_sensor_tag_setting(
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
async def setup_gateway_for_sensor_tag_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_sensor_tag_setting: PlantDto,
) -> GatewayDto:
    async with create_transaction_context("root") as ctx:
        create_gateway_command = CreateGatewayCommand(
            client_id=faker.uuid4(),
            name=faker.unique.city(),
            vendor=faker.company(),
            topic=f"{setup_plant_for_sensor_tag_setting.plant_uid}/{faker.random_int(min=1, max=100)}/{faker.random_element(elements=list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}",
        )
        await ctx.execute_command(create_gateway_command)
        gateways = await ctx.execute_query(
            GetPlantGatewaysQuery(plant_id=setup_plant_for_sensor_tag_setting.id)
        )
        assert (
            gateway := next(
                (gateway for gateway in gateways if gateway.name == create_gateway_command.name),
                None,
            )
        ) is not None
        return gateway


@pytest.fixture(scope="module")
async def setup_role_for_sensor_tag_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_sensor_tag_setting: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=["sensor_tag_setting:view_page", "sensor_tag_setting:update_sensor_tag"],
            plant_ids=[setup_plant_for_sensor_tag_setting.id],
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
def setup_user_for_sensor_tag_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_sensor_tag_setting: RoleDto,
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
                role_ids=[setup_role_for_sensor_tag_setting.id],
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
async def test_get_plant_sensor_tags(
    setup_user_for_sensor_tag_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_sensor_tag_setting: PlantDto,
    setup_gateway_for_sensor_tag_setting: GatewayDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_sensor_tag_setting() as ctx:
        metadata = ctx.metadata

        create_sensor_tag_command = CreateSensorTagCommand(
            client_id=setup_gateway_for_sensor_tag_setting.client_id,
            topic=f"{setup_plant_for_sensor_tag_setting.plant_uid}/{faker.random_int(min=1, max=100)}/{faker.random_element(elements=list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}",
        )
        await ctx.execute_command(create_sensor_tag_command)

        query = GetPlantSensorTagsQuery(plant_id=setup_plant_for_sensor_tag_setting.id)
        sensor_tags = await ctx.execute_query(query)
        assert (
            test_sensor_tag_id := next(
                (
                    sensor_tag.id
                    for sensor_tag in sensor_tags
                    if sensor_tag.topic == create_sensor_tag_command.topic
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as sensor_tag_setting_client:
        response = await sensor_tag_setting_client.get(
            f"/sensor_tag_setting/plants/{setup_plant_for_sensor_tag_setting.id}/sensor_tags"
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_sensor_tag_id),
        "name": create_sensor_tag_command.topic.split("/")[-1],
        "topic": create_sensor_tag_command.topic,
        "control": None,
    }


@pytest.mark.asyncio
async def test_get_sensor_tag_with_invalid_id(
    setup_user_for_sensor_tag_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_sensor_tag_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as sensor_tag_setting_client:
        response = await sensor_tag_setting_client.get(
            f"/sensor_tag_setting/sensor_tags/{GenericUUID.next_id()}"
        )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_sensor_tag_detail(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_user_for_sensor_tag_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_sensor_tag_setting: PlantDto,
    setup_gateway_for_sensor_tag_setting: GatewayDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_sensor_tag_setting() as ctx:
        metadata = ctx.metadata

        create_sensor_tag_command = CreateSensorTagCommand(
            client_id=setup_gateway_for_sensor_tag_setting.client_id,
            topic=f"{setup_plant_for_sensor_tag_setting.plant_uid}/{faker.random_int(min=1, max=100)}/{faker.random_element(elements=list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}",
        )
        await ctx.execute_command(create_sensor_tag_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        query = GetPlantSensorTagsQuery(plant_id=setup_plant_for_sensor_tag_setting.id)
        sensor_tags = await ctx.execute_query(query)
        assert (
            test_sensor_tag := next(
                (
                    sensor_tag
                    for sensor_tag in sensor_tags
                    if sensor_tag.topic == create_sensor_tag_command.topic
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as sensor_tag_setting_client:
        response = await sensor_tag_setting_client.get(
            f"/sensor_tag_setting/sensor_tags/{test_sensor_tag.id}"
        )
    assert response.status_code == 200
    assert response.json() == {
        "id": str(test_sensor_tag.id),
        "name": create_sensor_tag_command.topic.split("/")[-1],
        "topic": create_sensor_tag_command.topic,
        "control": None,
        "plant_id": str(setup_plant_for_sensor_tag_setting.id),
        "plant_name": setup_plant_for_sensor_tag_setting.name,
        "gateway_name": setup_gateway_for_sensor_tag_setting.name,
        "created_at": test_sensor_tag.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": test_sensor_tag.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


@pytest.mark.asyncio
async def test_update_sensor_tag(
    setup_user_for_sensor_tag_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_sensor_tag_setting: PlantDto,
    setup_gateway_for_sensor_tag_setting: GatewayDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_sensor_tag_setting() as ctx:
        metadata = ctx.metadata

        create_sensor_tag_command = CreateSensorTagCommand(
            client_id=setup_gateway_for_sensor_tag_setting.client_id,
            topic=f"{setup_plant_for_sensor_tag_setting.plant_uid}/{faker.random_int(min=1, max=100)}/{faker.random_element(elements=list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}",
        )
        await ctx.execute_command(create_sensor_tag_command)

        query = GetPlantSensorTagsQuery(plant_id=setup_plant_for_sensor_tag_setting.id)
        sensor_tags = await ctx.execute_query(query)
        assert (
            test_sensor_tag_id := next(
                (
                    sensor_tag.id
                    for sensor_tag in sensor_tags
                    if sensor_tag.topic == create_sensor_tag_command.topic
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as sensor_tag_setting_client:
        response = await sensor_tag_setting_client.patch(
            f"/sensor_tag_setting/sensor_tags/{test_sensor_tag_id}",
            json={"name": faker.unique.city(), "control": True},
        )
    assert response.status_code == 204
