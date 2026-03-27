from collections import defaultdict
import uuid
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, date
from typing import AsyncContextManager, ContextManager, Literal

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.ems.application.queries import GetKwhUsageTrendQuery
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.modules.iot_infra.application.commands import (
    AppendTimeSeriesCommand,
    CreateDeviceCommand,
    CreateGatewayCommand,
    CreatePlantCommand,
    CreateSensorTagCommand,
    CreateNodeCommand,
)
from src.modules.iot_infra.application.dtos import DeviceDto, PlantDto, NodeDto
from src.modules.iot_infra.application.queries import (
    GetGatewayQuery,
    GetPlantDevicesQuery,
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
    GetPlantNodesQuery,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_electricity_consumption_statistics(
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
async def setup_device_for_electricity_consumption_statistics(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_consumption_statistics: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = f"{setup_plant_for_electricity_consumption_statistics.plant_uid}/{faker.random_int(min=1, max=100)}"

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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_electricity_consumption_statistics.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_electricity_consumption_statistics.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_electricity_consumption_statistics.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_node_for_electricity_consumption_statistics(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_consumption_statistics: PlantDto,
    setup_device_for_electricity_consumption_statistics: DeviceDto,
) -> NodeDto:
    async with create_transaction_context("root") as ctx:
        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_electricity_consumption_statistics.id,
            name=uuid.uuid4().hex,
            device_ids=[setup_device_for_electricity_consumption_statistics.id],
        )
        await ctx.execute_command(create_node_command)

        nodes = await ctx.execute_query(
            GetPlantNodesQuery(plant_id=setup_plant_for_electricity_consumption_statistics.id)
        )
        assert (
            node := next((node for node in nodes if node.name == create_node_command.name), None)
        ) is not None

        return node


@pytest.fixture(scope="module")
async def setup_sensor_tags_raw_data_electricity_consumption_statistics(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_consumption_statistics: PlantDto,
    setup_device_for_electricity_consumption_statistics: DeviceDto,
) -> dict[GenericUUID, dict[datetime, float]]:
    async with create_transaction_context("root") as ctx:
        sensor_tags = await ctx.execute_query(
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_electricity_consumption_statistics.id)
        )

        filter_sensor_tags: dict[GenericUUID, dict[datetime, float]] = {
            sensor_tag.id: {
                datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                + timedelta(minutes=i): faker.pyint(min_value=0, max_value=100)
                for i in range(3 * 60)
            }
            for sensor_tag in setup_device_for_electricity_consumption_statistics.sensor_tags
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
async def setup_role_for_electricity_consumption_statistics(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_consumption_statistics: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            permissions=["electricity_consumption_statistics:view_page"],
            plant_ids=[setup_plant_for_electricity_consumption_statistics.id],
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
def setup_user_for_electricity_consumption_statistics(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_electricity_consumption_statistics: RoleDto,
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
                role_ids=[setup_role_for_electricity_consumption_statistics.id],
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
async def test_get_plant_areas(
    setup_user_for_electricity_consumption_statistics: Callable[
        [], AsyncContextManager[TransactionContext]
    ],
    setup_plant_for_electricity_consumption_statistics: PlantDto,
    setup_node_for_electricity_consumption_statistics: NodeDto,
    setup_device_for_electricity_consumption_statistics: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_consumption_statistics() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/electricity_consumption_statistics/plants/{setup_plant_for_electricity_consumption_statistics.id}/areas"
        )
    assert response.status_code == 200
    actual_sorted = sorted(response.json(), key=lambda x: str(x["id"]))
    expected_sorted = sorted(
        [
            {
                "id": str(setup_node_for_electricity_consumption_statistics.id),
                "name": setup_node_for_electricity_consumption_statistics.name,
            },
            {
                "id": str(setup_device_for_electricity_consumption_statistics.id),
                "name": setup_device_for_electricity_consumption_statistics.name,
            },
        ],
        key=lambda x: str(x["id"]),
    )
    assert actual_sorted == expected_sorted


@pytest.mark.parametrize("group_type", ["days", "months"])
@pytest.mark.asyncio
async def test_get_kwh_usage(
    group_type: Literal["days", "months"],
    setup_user_for_electricity_consumption_statistics: Callable[
        [], AsyncContextManager[TransactionContext]
    ],
    setup_device_for_electricity_consumption_statistics: DeviceDto,
    setup_sensor_tags_raw_data_electricity_consumption_statistics: dict[  # pyright: ignore[reportUnusedParameter]
        GenericUUID, dict[datetime, float]
    ],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_consumption_statistics() as ctx:
        metadata = ctx.metadata

        kwh_usages = await ctx.execute_query(
            GetKwhUsageTrendQuery(
                start_date=date.today() - timedelta(days=1),
                end_date=date.today(),
                area_ids=[setup_device_for_electricity_consumption_statistics.id],
                group_type=group_type,
            )
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/electricity_consumption_statistics/get_kwh_usage",
            params={
                "start_date": (date.today() - timedelta(days=1)).strftime("%Y-%m-%d"),
                "end_date": date.today().strftime("%Y-%m-%d"),
                "area_ids": [str(setup_device_for_electricity_consumption_statistics.id)],
                "range_type": group_type,
            },
        )

    assert response.status_code == 200

    mapping: defaultdict[datetime, float] = defaultdict(float)
    for kwh_usage in kwh_usages[0].kwh_list:
        mapping[kwh_usage.timestamp] += kwh_usage.kwh
    assert response.json() == [
        {
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "kwh": kwh,
        }
        for timestamp, kwh in sorted(mapping.items())
    ]
