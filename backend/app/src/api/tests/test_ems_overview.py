import uuid
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, date
from typing import AsyncContextManager, ContextManager, Literal

import pandas as pd
import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.ems.application.commands import CreateContractedDemandCommand
from src.modules.ems.application.queries import (
    GetCarbonEmissionComparisionQuery,
    GetDemandKwTrendQuery,
    GetKwhUsageComparisionQuery,
    GetKwhUsageTrendQuery,
)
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
async def setup_plant_for_ems_overview(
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
async def setup_device_for_ems_overview(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_ems_overview: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = (
            f"{setup_plant_for_ems_overview.plant_uid}/{faker.random_int(min=1, max=100)}"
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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_ems_overview.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_ems_overview.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_ems_overview.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_sensor_tags_raw_data_for_ems_overview(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_ems_overview: PlantDto,
    setup_device_for_ems_overview: DeviceDto,
) -> dict[GenericUUID, dict[datetime, float]]:
    async with create_transaction_context("root") as ctx:
        sensor_tags = await ctx.execute_query(
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_ems_overview.id)
        )

        filter_sensor_tags: dict[GenericUUID, dict[datetime, float]] = {
            sensor_tag.id: {
                datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                + timedelta(minutes=i): faker.pyint(min_value=0, max_value=100)
                for i in range(3 * 60)
            }
            for sensor_tag in setup_device_for_ems_overview.sensor_tags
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
async def setup_role_for_ems_overview(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_ems_overview: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            permissions=["ems_overview:view_page"],
            plant_ids=[setup_plant_for_ems_overview.id],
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
def setup_user_for_ems_overview(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_ems_overview: RoleDto,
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
                role_ids=[setup_role_for_ems_overview.id],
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
    setup_user_for_ems_overview: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_ems_overview: PlantDto,
    setup_device_for_ems_overview: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_ems_overview() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/ems_overview/plants/{setup_plant_for_ems_overview.id}/devices"
        )
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(setup_device_for_ems_overview.id),
            "name": setup_device_for_ems_overview.name,
        }
    ]


@pytest.mark.asyncio
async def test_get_devices_carbon_emission(
    setup_user_for_ems_overview: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_ems_overview: DeviceDto,
    setup_sensor_tags_raw_data_for_ems_overview: dict[GenericUUID, dict[datetime, float]],  # pyright: ignore[reportUnusedParameter]
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_ems_overview() as ctx:
        metadata = ctx.metadata

        carbon_emission = await ctx.execute_query(
            GetCarbonEmissionComparisionQuery(
                start_date=date.today() - timedelta(days=365),
                end_date=date.today(),
                area_ids=[setup_device_for_ems_overview.id],
            )
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/ems_overview/get_devices_carbon_emission_comparison",
            params={
                "start_date": (date.today() - timedelta(days=365)).strftime("%Y-%m-%d"),
                "end_date": date.today().strftime("%Y-%m-%d"),
                "device_ids": [str(setup_device_for_ems_overview.id)],
            },
        )

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(setup_device_for_ems_overview.id),
            "name": setup_device_for_ems_overview.name,
            "co2": carbon_emission[0].co2,
        }
    ]


@pytest.mark.asyncio
async def test_get_devices_kwh_usage_comparison(
    setup_user_for_ems_overview: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_ems_overview: DeviceDto,
    setup_sensor_tags_raw_data_for_ems_overview: dict[GenericUUID, dict[datetime, float]],  # pyright: ignore[reportUnusedParameter]
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_ems_overview() as ctx:
        metadata = ctx.metadata

        kwh_usage = await ctx.execute_query(
            GetKwhUsageComparisionQuery(
                start_date=date.today() - timedelta(days=1),
                end_date=date.today(),
                area_ids=[setup_device_for_ems_overview.id],
            )
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/ems_overview/get_devices_kwh_usage_comparison",
            params={
                "start_date": (date.today() - timedelta(days=1)).strftime("%Y-%m-%d"),
                "end_date": date.today().strftime("%Y-%m-%d"),
                "device_ids": [str(setup_device_for_ems_overview.id)],
            },
        )

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(setup_device_for_ems_overview.id),
            "name": setup_device_for_ems_overview.name,
            "kwh": kwh_usage[0].kwh,
        }
    ]


@pytest.mark.parametrize("range_type", ["hours", "days"])
@pytest.mark.asyncio
async def test_get_devices_demand_kw_trend(
    range_type: Literal["hours", "days"],
    setup_user_for_ems_overview: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_ems_overview: DeviceDto,
    setup_sensor_tags_raw_data_for_ems_overview: dict[GenericUUID, dict[datetime, float]],  # pyright: ignore[reportUnusedParameter]
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_ems_overview() as ctx:
        metadata = ctx.metadata

        devices_demand_kw_trend = await ctx.execute_query(
            GetDemandKwTrendQuery(
                start_at=(datetime.now() - timedelta(days=1)).replace(
                    hour=0, minute=0, second=0, microsecond=0
                ),
                end_at=datetime.now().replace(hour=23, minute=59, second=59, microsecond=999999),
                area_ids=[setup_device_for_ems_overview.id],
                group_type=range_type,
            )
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/ems_overview/get_devices_demand_kw_trend",
            params={
                "start_date": (date.today() - timedelta(days=1)).strftime("%Y-%m-%d"),
                "end_date": date.today().strftime("%Y-%m-%d"),
                "device_ids": [str(setup_device_for_ems_overview.id)],
                "range_type": range_type,
            },
        )

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(setup_device_for_ems_overview.id),
            "name": setup_device_for_ems_overview.name,
            "demand_kw_list": [
                {
                    "timestamp": demand_kw.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "demand_kw": demand_kw.demand_kw,
                }
                for demand_kw in devices_demand_kw_trend[0].demand_kw_list
            ],
        }
    ]


@pytest.mark.asyncio
async def test_get_plant_contracted_demands(
    setup_user_for_ems_overview: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_ems_overview: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_ems_overview() as ctx:
        metadata = ctx.metadata

        create_contracted_demand_command = CreateContractedDemandCommand(
            plant_id=setup_device_for_ems_overview.plant_id,
            effective_date=date.today() - timedelta(days=1),
            demand_kw=float(100),
        )
        await ctx.execute_command(create_contracted_demand_command)

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/ems_overview/plants/{setup_device_for_ems_overview.plant_id}/contracted_demands",
            params={
                "start_date": (date.today().replace(day=1)).strftime("%Y-%m-%d"),
                "end_date": date.today().strftime("%Y-%m-%d"),
            },
        )

    assert response.status_code == 200
    assert response.json() == [
        {
            "timestamp": timestamp.to_pydatetime().strftime("%Y-%m-%d %H:%M:%S"),
            "demand_kw": create_contracted_demand_command.demand_kw
            if timestamp.to_pydatetime()
            >= (datetime.now() - timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            else None,
        }
        for timestamp in pd.date_range(
            start=date.today().replace(day=1),
            end=date.today(),
            normalize=True,
            freq="D",
        )
    ]


@pytest.mark.parametrize("range_type", ["hours", "days"])
@pytest.mark.asyncio
async def test_get_devices_kwh_usage_trend(
    range_type: Literal["hours", "days"],
    setup_user_for_ems_overview: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_ems_overview: DeviceDto,
    setup_sensor_tags_raw_data_for_ems_overview: dict[GenericUUID, dict[datetime, float]],  # pyright: ignore[reportUnusedParameter]
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_ems_overview() as ctx:
        metadata = ctx.metadata

        devices_kwh_usage_trend = await ctx.execute_query(
            GetKwhUsageTrendQuery(
                start_date=date.today() - timedelta(days=1),
                end_date=date.today(),
                area_ids=[setup_device_for_ems_overview.id],
                group_type=range_type,
            )
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/ems_overview/get_devices_kwh_usage_trend",
            params={
                "start_date": (date.today() - timedelta(days=1)).strftime("%Y-%m-%d"),
                "end_date": date.today().strftime("%Y-%m-%d"),
                "device_ids": [str(setup_device_for_ems_overview.id)],
                "range_type": range_type,
            },
        )

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(setup_device_for_ems_overview.id),
            "name": setup_device_for_ems_overview.name,
            "kwh_list": [
                {
                    "timestamp": kwh_usage.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "kwh": kwh_usage.kwh,
                }
                for kwh_usage in devices_kwh_usage_trend[0].kwh_list
            ],
        }
    ]
