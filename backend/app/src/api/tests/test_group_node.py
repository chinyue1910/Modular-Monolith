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
from src.modules.iot_infra.application.dtos import PlantDto, DeviceDto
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
async def setup_plant_for_group_node(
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
async def setup_device_for_group_node(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = f"{setup_plant_for_group_node.plant_uid}/{random.randint(1, 100)}"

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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_group_node.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_group_node.id,
            name=faker.word(),
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_group_node.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_role_for_group_node(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=[
                "group_node:view_page",
                "group_node:create_node",
                "group_node:update_node",
                "group_node:delete_node",
            ],
            plant_ids=[setup_plant_for_group_node.id],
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
def setup_user_for_group_node(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_group_node: RoleDto,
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
                role_ids=[setup_role_for_group_node.id],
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
async def test_get_plant_nodes(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_user_for_group_node: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
    setup_device_for_group_node: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_group_node() as ctx:
        metadata = ctx.metadata

        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_group_node.id,
            name=faker.word(),
            node_ids=[setup_device_for_group_node.id],
        )
        await ctx.execute_command(create_node_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        query = GetPlantNodesQuery(plant_id=setup_plant_for_group_node.id)
        nodes = await ctx.execute_query(query)
        assert (
            test_node_id := next(
                (node.id for node in nodes if node.name == create_node_command.name),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as group_node_client:
        response = await group_node_client.get(
            f"/group_node/plants/{setup_plant_for_group_node.id}/nodes"
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 2

    actual_sorted = sorted(response.json()["items"], key=lambda x: str(x["id"]))
    expected_sorted = sorted(
        [
            {
                "id": str(test_node_id),
                "name": create_node_command.name,
                "plant_id": str(setup_plant_for_group_node.id),
                "plant_name": setup_plant_for_group_node.name,
                "creator": metadata["name"],
            },
            {
                "id": str(setup_device_for_group_node.id),
                "name": setup_device_for_group_node.name,
                "plant_id": str(setup_plant_for_group_node.id),
                "plant_name": setup_plant_for_group_node.name,
                "creator": setup_device_for_group_node.creator,
            },
        ],
        key=lambda x: str(x["id"]),
    )
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_node_with_invalid_id(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as group_node_client:
        response = await group_node_client.get(f"/group_node/nodes/{GenericUUID.next_id()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_single_node(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_user_for_group_node: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
    setup_device_for_group_node: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_group_node() as ctx:
        metadata = ctx.metadata

        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_group_node.id,
            name=faker.word(),
            node_ids=[setup_device_for_group_node.id],
        )
        await ctx.execute_command(create_node_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        query = GetPlantNodesQuery(plant_id=setup_plant_for_group_node.id)
        nodes = await ctx.execute_query(query)
        assert (
            test_node_id := next(
                (node.id for node in nodes if node.name == create_node_command.name),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as group_node_client:
        response = await group_node_client.get(f"/group_node/nodes/{test_node_id}")
    assert response.status_code == 200
    assert response.json()["id"] == str(test_node_id)
    assert response.json()["name"] == create_node_command.name
    assert response.json()["plant_id"] == str(setup_plant_for_group_node.id)
    assert response.json()["plant_name"] == setup_plant_for_group_node.name
    assert response.json()["creator"] == metadata["name"]
    assert response.json()["nodes"][0] == {
        "id": str(setup_device_for_group_node.id),
        "name": setup_device_for_group_node.name,
        "plant_id": str(setup_plant_for_group_node.id),
        "plant_name": setup_plant_for_group_node.name,
        "creator": setup_device_for_group_node.creator,
    }


@pytest.mark.asyncio
async def test_create_node_with_invalid_node_id(
    setup_user_for_group_node: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_group_node() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as group_node_client:
        response = await group_node_client.post(
            f"/group_node/plants/{setup_plant_for_group_node.id}/nodes",
            json={"name": faker.word(), "node_ids": [str(GenericUUID.next_id())]},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_node(
    setup_user_for_group_node: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
    setup_device_for_group_node: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_group_node() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as group_node_client:
        response = await group_node_client.post(
            f"/group_node/plants/{setup_plant_for_group_node.id}/nodes",
            json={"name": faker.word(), "node_ids": [str(setup_device_for_group_node.id)]},
        )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_update_node_with_ancestor_node_id(
    setup_user_for_group_node: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
    setup_device_for_group_node: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_group_node() as ctx:
        metadata = ctx.metadata

        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_group_node.id,
            name=faker.word(),
            node_ids=[setup_device_for_group_node.id],
        )
        await ctx.execute_command(create_node_command)
        nodes = await ctx.execute_query(GetPlantNodesQuery(plant_id=setup_plant_for_group_node.id))
        assert (
            test_node_id := next(
                (node.id for node in nodes if node.name == create_node_command.name),
                None,
            )
        ) is not None

        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_group_node.id,
            name=faker.word(),
            node_ids=[test_node_id],
        )
        await ctx.execute_command(create_node_command)
        nodes = await ctx.execute_query(GetPlantNodesQuery(plant_id=setup_plant_for_group_node.id))
        assert (
            ancestor_node_id := next(
                (node.id for node in nodes if node.name == create_node_command.name),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as group_node_client:
        response = await group_node_client.patch(
            f"/group_node/nodes/{test_node_id}",
            json={"name": faker.word(), "node_ids": [str(ancestor_node_id)]},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_node_with_invalid_node_id(
    setup_user_for_group_node: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
    setup_device_for_group_node: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_group_node() as ctx:
        metadata = ctx.metadata

        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_group_node.id,
            name=faker.word(),
            node_ids=[setup_device_for_group_node.id],
        )
        await ctx.execute_command(create_node_command)
        nodes = await ctx.execute_query(GetPlantNodesQuery(plant_id=setup_plant_for_group_node.id))
        assert (
            test_node_id := next(
                (node.id for node in nodes if node.name == create_node_command.name),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as group_node_client:
        response = await group_node_client.patch(
            f"/group_node/nodes/{test_node_id}",
            json={"name": faker.word(), "node_ids": [str(GenericUUID.next_id())]},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_node(
    setup_user_for_group_node: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
    setup_device_for_group_node: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_group_node() as ctx:
        metadata = ctx.metadata

        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_group_node.id,
            name=faker.word(),
            node_ids=[setup_device_for_group_node.id],
        )
        await ctx.execute_command(create_node_command)
        nodes = await ctx.execute_query(GetPlantNodesQuery(plant_id=setup_plant_for_group_node.id))
        assert (
            test_node_id := next(
                (node.id for node in nodes if node.name == create_node_command.name),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as group_node_client:
        response = await group_node_client.patch(
            f"/group_node/nodes/{test_node_id}",
            json={"name": faker.word(), "node_ids": [str(setup_device_for_group_node.id)]},
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_node(
    setup_user_for_group_node: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_group_node: PlantDto,
    setup_device_for_group_node: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_group_node() as ctx:
        metadata = ctx.metadata

        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_group_node.id,
            name=faker.word(),
            node_ids=[setup_device_for_group_node.id],
        )
        await ctx.execute_command(create_node_command)
        nodes = await ctx.execute_query(GetPlantNodesQuery(plant_id=setup_plant_for_group_node.id))
        assert (
            test_node_id := next(
                (node.id for node in nodes if node.name == create_node_command.name),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as group_node_client:
        response = await group_node_client.delete(f"/group_node/nodes/{test_node_id}")
    assert response.status_code == 204
