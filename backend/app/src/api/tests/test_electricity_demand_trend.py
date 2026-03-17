import uuid
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import AsyncContextManager, ContextManager

import pandas as pd
import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.ems.application.queries import (
    GetDemandKwTrendQuery,
    GetPlantContractedDemandsQuery,
)
from src.modules.ems.application.commands import CreateContractedDemandCommand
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
    GetGatewayQuery,
    GetPlantDevicesQuery,
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_electricity_demand_trend(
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
async def setup_device_for_electricity_demand_trend(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_demand_trend: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = f"{setup_plant_for_electricity_demand_trend.plant_uid}/{faker.random_int(min=1, max=100)}"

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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_electricity_demand_trend.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_electricity_demand_trend.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_electricity_demand_trend.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_sensor_tags_raw_data_electricity_demand_trend(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_demand_trend: PlantDto,
    setup_device_for_electricity_demand_trend: DeviceDto,
) -> dict[GenericUUID, dict[datetime, float]]:
    async with create_transaction_context("root") as ctx:
        sensor_tags = await ctx.execute_query(
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_electricity_demand_trend.id)
        )

        filter_sensor_tags: dict[GenericUUID, dict[datetime, float]] = {
            sensor_tag.id: {
                datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                + timedelta(minutes=i): faker.pyint(min_value=0, max_value=100)
                for i in range(3 * 60)
            }
            for sensor_tag in setup_device_for_electricity_demand_trend.sensor_tags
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
async def setup_role_for_electricity_demand_trend(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_demand_trend: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            permissions=["electricity_demand_trend:view_page"],
            plant_ids=[setup_plant_for_electricity_demand_trend.id],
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
def setup_user_for_electricity_demand_trend(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_electricity_demand_trend: RoleDto,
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
                role_ids=[setup_role_for_electricity_demand_trend.id],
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
    setup_user_for_electricity_demand_trend: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_demand_trend: PlantDto,
    setup_device_for_electricity_demand_trend: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_demand_trend() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/electricity_demand_trend/plants/{setup_plant_for_electricity_demand_trend.id}/areas"
        )
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(setup_device_for_electricity_demand_trend.id),
            "name": setup_device_for_electricity_demand_trend.name,
        }
    ]


@pytest.mark.asyncio
async def test_get_areas_demand_kw(
    setup_user_for_electricity_demand_trend: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_electricity_demand_trend: DeviceDto,
    setup_sensor_tags_raw_data_electricity_demand_trend: dict[  # pyright: ignore[reportUnusedParameter]
        GenericUUID, dict[datetime, float]
    ],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_demand_trend() as ctx:
        metadata = ctx.metadata

        areas_demand_kw = await ctx.execute_query(
            GetDemandKwTrendQuery(
                start=datetime.now() - timedelta(hours=12),
                end=datetime.now(),
                area_ids=[setup_device_for_electricity_demand_trend.id],
            )
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/electricity_demand_trend/get_areas_demand_kw",
            params={
                "start": (datetime.now() - timedelta(hours=12)).strftime("%Y-%m-%d %H:%M:%S"),
                "end": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "area_ids": [str(setup_device_for_electricity_demand_trend.id)],
            },
        )

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(setup_device_for_electricity_demand_trend.id),
            "name": setup_device_for_electricity_demand_trend.name,
            "demand_kw": [
                {
                    "timestamp": demand_kw.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "demand_kw": demand_kw.demand_kw,
                }
                for demand_kw in areas_demand_kw[0].demand_kw_list
            ],
        }
    ]


@pytest.mark.asyncio
async def test_get_plant_contracted_demands(
    setup_user_for_electricity_demand_trend: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_demand_trend: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_demand_trend() as ctx:
        metadata = ctx.metadata

        create_contracted_demand_command = CreateContractedDemandCommand(
            plant_id=setup_plant_for_electricity_demand_trend.id,
            contracted_demand=100,
            effective_date=datetime.today(),
        )
        await ctx.execute_command(create_contracted_demand_command)

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/electricity_demand_trend/plants/{setup_plant_for_electricity_demand_trend.id}/contracted_demands",
            params={
                "start": (datetime.now() - timedelta(hours=12)).strftime("%Y-%m-%d %H:%M:%S"),
                "end": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            },
        )

    assert response.status_code == 200
    assert response.json() == [
        {
            "timestamp": demand_kw.to_pydatetime().strftime("%Y-%m-%d %H:%M:%S"),
            "demand_kw": create_contracted_demand_command.contracted_demand
            if demand_kw.to_pydatetime()
            >= datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            else None,
        }
        for demand_kw in pd.date_range(
            start=pd.Timestamp(datetime.now() - timedelta(hours=12)).ceil("15min"),
            end=pd.Timestamp(datetime.now() - timedelta(minutes=15)).floor("15min"),
            freq="15min",
        )
    ]
