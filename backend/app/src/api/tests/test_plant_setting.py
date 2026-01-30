import random
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import Any, AsyncContextManager, ContextManager

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider, FakeNotifyProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.modules.iot_infra.application.commands import (
    CreateGatewayCommand,
    CreatePlantCommand,
    CreateSensorTagCommand,
)
from src.modules.iot_infra.application.dtos import PlantDto
from src.modules.iot_infra.application.queries import GetPlantsQuery
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_role_for_plant_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=[
                "plant_setting:view_page",
                "plant_setting:create_plant",
                "plant_setting:update_plant",
                "plant_setting:delete_plant",
            ],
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
def setup_user_for_plant_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_plant_setting: RoleDto,
    fake_cache_provider: FakeCacheProvider,
) -> Callable[[], AsyncContextManager[TransactionContext]]:
    @asynccontextmanager
    async def _make_transaction_context() -> AsyncGenerator[TransactionContext, None]:
        account = faker.user_name()
        email = faker.email()
        async with create_transaction_context("root") as ctx:
            command = CreateUserCommand(
                account=account,
                name=faker.user_name(),
                email=email,
                password="a1234567",
                role_ids=[setup_role_for_plant_setting.id],
            )
            await ctx.execute_command(command)

        async with create_transaction_context(account) as ctx:
            assert (
                email_verification_code := fake_cache_provider.get("email_verification:" + email)
            ) is not None
            await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))
            ctx.metadata = {"account": account}
            yield ctx

    return _make_transaction_context


@pytest.mark.asyncio
async def test_get_all_plants(
    setup_user_for_plant_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_plant_setting() as ctx:
        metadata = ctx.metadata

        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city(), city=faker.city()
        )
        await ctx.execute_command(create_plant_command)
        plants = await ctx.execute_query(GetPlantsQuery())
        assert (
            test_plant_id := next(
                (plant.id for plant in plants if plant.name == create_plant_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as plant_setting_client:
        response = await plant_setting_client.get("/plant_setting/plants")
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_plant_id),
        "name": create_plant_command.name,
        "city": create_plant_command.city,
    }


@pytest.mark.asyncio
async def test_get_plant_with_invalid_id(
    setup_user_for_plant_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_plant_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as plant_setting_client:
        response = await plant_setting_client.get(f"/plant_setting/plants/{GenericUUID.next_id()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_single_plant(
    setup_user_for_plant_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_plant_setting() as ctx:
        metadata = ctx.metadata

        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city(), city=faker.city()
        )
        await ctx.execute_command(create_plant_command)
        plants = await ctx.execute_query(GetPlantsQuery())
        assert (
            test_plant_id := next(
                (plant.id for plant in plants if plant.name == create_plant_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as plant_setting_client:
        response = await plant_setting_client.get(f"/plant_setting/plants/{test_plant_id}")
    assert response.status_code == 200
    assert response.json()["id"] == str(test_plant_id)
    assert response.json()["name"] == create_plant_command.name
    assert response.json()["city"] == create_plant_command.city


@pytest.mark.asyncio
async def test_create_plant_with_duplicate_plant_uid(
    setup_user_for_plant_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_plant_setting() as ctx:
        metadata = ctx.metadata

        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city()
        )
        await ctx.execute_command(create_plant_command)

    with create_api_client(metadata["account"]) as plant_setting_client:
        response = await plant_setting_client.post(
            "/plant_setting/plants",
            json={"plant_uid": create_plant_command.plant_uid, "name": faker.unique.city()},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_plant(
    setup_user_for_plant_setting: Callable[[], AsyncContextManager[TransactionContext]],
    fake_notify_provider: FakeNotifyProvider,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_plant_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as plant_setting_client:
        response = await plant_setting_client.post(
            "/plant_setting/plants",
            json={
                "plant_uid": faker.word().upper(),
                "name": faker.unique.city(),
            },
        )
    assert response.status_code == 201

    assert metadata["account"] in fake_notify_provider.sent_messages
    assert "root" in fake_notify_provider.sent_messages


@pytest.mark.asyncio
async def test_update_plant(
    setup_user_for_plant_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_plant_setting() as ctx:
        metadata = ctx.metadata

        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city()
        )
        await ctx.execute_command(create_plant_command)
        plants = await ctx.execute_query(GetPlantsQuery())
        assert (
            plant_id := next(
                (plant.id for plant in plants if plant.name == create_plant_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as plant_setting_client:
        response = await plant_setting_client.patch(
            f"/plant_setting/plants/{plant_id}",
            json={"name": faker.unique.city()},
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_plant_with_gateway_or_sensor_tag_binding(
    setup_user_for_plant_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_plant_setting() as ctx:
        metadata = ctx.metadata

        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city()
        )
        await ctx.execute_command(create_plant_command)
        plants = await ctx.execute_query(GetPlantsQuery())
        assert (
            test_plant_id := next(
                (plant.id for plant in plants if plant.name == create_plant_command.name), None
            )
        ) is not None

        create_gateway_command = CreateGatewayCommand(
            client_id=faker.uuid4(),
            name=faker.unique.city(),
            vendor=faker.company(),
            topic=f"{create_plant_command.plant_uid}/{random.randint(1, 100)}/{random.choice(list(DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()))}",
        )
        await ctx.execute_command(create_gateway_command)

        create_sensor_tag_command = CreateSensorTagCommand(
            client_id=create_gateway_command.client_id,
            topic=create_gateway_command.topic,
        )
        await ctx.execute_command(create_sensor_tag_command)

    with create_api_client(metadata["account"]) as plant_setting_client:
        response = await plant_setting_client.delete(f"/plant_setting/plants/{test_plant_id}")
    assert response.status_code == 400


# test delete plant
@pytest.mark.asyncio
async def test_delete_plant(
    setup_user_for_plant_setting: Callable[[], AsyncContextManager[TransactionContext]],
    fake_notify_provider: FakeNotifyProvider,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_plant_setting() as ctx:
        metadata = ctx.metadata

        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city()
        )
        await ctx.execute_command(create_plant_command)
        plants = await ctx.execute_query(GetPlantsQuery())
        assert (
            test_plant_id := next(
                (plant.id for plant in plants if plant.name == create_plant_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as plant_setting_client:
        response = await plant_setting_client.delete(f"/plant_setting/plants/{test_plant_id}")
    assert response.status_code == 204

    assert metadata["account"] in fake_notify_provider.sent_messages
    assert "root" in fake_notify_provider.sent_messages
