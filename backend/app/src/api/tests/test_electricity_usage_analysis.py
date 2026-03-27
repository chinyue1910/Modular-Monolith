import uuid
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, date
from typing import AsyncContextManager, ContextManager
from collections import defaultdict
from dateutil.relativedelta import relativedelta

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider
from src.modules.ems.application.commands import CreateTimeOfUseCommand
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.ems.application.queries import (
    GetTariffsQuery,
    GetTimeOfUseQuery,
    GetFeePredictQuery,
    GetDemandKwTrendQuery,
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

_TARIFF_CONFIG = {
    "basic_fee": {"single": 129.10, "three": 262.50},
    "time_range": {
        "summer": {
            "weekday": {
                "peak": [{"start": "09:00", "end": "24:00"}],
                "shoulder": [],
                "off_peak": [{"start": "00:00", "end": "09:00"}],
            },
            "saturday": {
                "peak": [],
                "shoulder": [{"start": "09:00", "end": "24:00"}],
                "off_peak": [{"start": "00:00", "end": "09:00"}],
            },
        },
        "non_summer": {
            "weekday": {
                "peak": [
                    {"start": "06:00", "end": "11:00"},
                    {"start": "14:00", "end": "24:00"},
                ],
                "off_peak": [
                    {"start": "00:00", "end": "06:00"},
                    {"start": "11:00", "end": "14:00"},
                ],
            },
            "saturday": {
                "shoulder": [
                    {"start": "06:00", "end": "11:00"},
                    {"start": "14:00", "end": "24:00"},
                ],
                "off_peak": [
                    {"start": "00:00", "end": "06:00"},
                    {"start": "11:00", "end": "14:00"},
                ],
            },
        },
    },
    "energy_rate": {
        "summer": {
            "weekday": {"peak": 5.54, "shoulder": 0, "off_peak": 2.27},
            "saturday": {"peak": 0, "shoulder": 2.76, "off_peak": 2.27},
        },
        "non_summer": {
            "weekday": {"peak": 5.39, "shoulder": 0, "off_peak": 2.15},
            "saturday": {"peak": 0, "shoulder": 2.65, "off_peak": 2.15},
        },
    },
    "demand_rate": {
        "summer": {"contract": 236.2},
        "non_summer": {"contract": 173.2},
    },
}


@pytest.fixture(scope="module")
async def setup_plant_for_electricity_usage_analysis(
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
async def setup_device_for_electricity_usage_analysis(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_usage_analysis: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = f"{setup_plant_for_electricity_usage_analysis.plant_uid}/{faker.random_int(min=1, max=100)}"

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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_electricity_usage_analysis.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_electricity_usage_analysis.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_electricity_usage_analysis.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_node_for_electricity_usage_analysis(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_usage_analysis: PlantDto,
    setup_device_for_electricity_usage_analysis: DeviceDto,
) -> NodeDto:
    async with create_transaction_context("root") as ctx:
        create_node_command = CreateNodeCommand(
            plant_id=setup_plant_for_electricity_usage_analysis.id,
            name=uuid.uuid4().hex,
            device_ids=[setup_device_for_electricity_usage_analysis.id],
        )
        await ctx.execute_command(create_node_command)

        nodes = await ctx.execute_query(
            GetPlantNodesQuery(plant_id=setup_plant_for_electricity_usage_analysis.id)
        )
        assert (
            node := next((node for node in nodes if node.name == create_node_command.name), None)
        ) is not None

        return node


@pytest.fixture(scope="module")
async def setup_sensor_tags_raw_data_electricity_usage_analysis(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_usage_analysis: PlantDto,
    setup_device_for_electricity_usage_analysis: DeviceDto,
) -> dict[GenericUUID, dict[datetime, float]]:
    async with create_transaction_context("root") as ctx:
        sensor_tags = await ctx.execute_query(
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_electricity_usage_analysis.id)
        )

        filter_sensor_tags: dict[GenericUUID, dict[datetime, float]] = {
            sensor_tag.id: {
                datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                + timedelta(minutes=i): faker.pyint(min_value=0, max_value=100)
                for i in range(3 * 60)
            }
            for sensor_tag in setup_device_for_electricity_usage_analysis.sensor_tags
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
async def setup_role_for_electricity_usage_analysis(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_electricity_usage_analysis: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            permissions=["electricity_usage_analysis:view_page"],
            plant_ids=[setup_plant_for_electricity_usage_analysis.id],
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
def setup_user_for_electricity_usage_analysis(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_electricity_usage_analysis: RoleDto,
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
                role_ids=[setup_role_for_electricity_usage_analysis.id],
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
async def test_get_tariffs(
    setup_user_for_electricity_usage_analysis: Callable[
        [], AsyncContextManager[TransactionContext]
    ],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_usage_analysis() as ctx:
        metadata = ctx.metadata

        create_time_of_use_command = CreateTimeOfUseCommand(
            version=uuid.uuid4().hex,
            currency="NTD",
            start_date=date.today() + relativedelta(years=1),
            summer_start="05-16",
            summer_end="10-15",
            tariffs=[{"name": "標準用電時間電價 二段式時間電價", **_TARIFF_CONFIG}],
        )
        await ctx.execute_command(create_time_of_use_command)

        tariffs = await ctx.execute_query(
            GetTariffsQuery(date=create_time_of_use_command.start_date)
        )
        assert (
            test_tariff_id := next(
                (
                    tariff.id
                    for tariff in tariffs
                    if tariff.name == create_time_of_use_command.tariffs[0]["name"]
                )
            )
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/electricity_usage_analysis/tariffs",
            params={"date": create_time_of_use_command.start_date.strftime("%Y-%m-%d")},
        )
        assert response.status_code == 200
        assert response.json() == [
            {
                "id": str(test_tariff_id),
                "name": create_time_of_use_command.tariffs[0]["name"],
            }
        ]


@pytest.mark.asyncio
async def test_get_time_of_use(
    setup_user_for_electricity_usage_analysis: Callable[
        [], AsyncContextManager[TransactionContext]
    ],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_usage_analysis() as ctx:
        metadata = ctx.metadata

        create_time_of_use_command = CreateTimeOfUseCommand(
            version=uuid.uuid4().hex,
            currency="NTD",
            start_date=date.today() + relativedelta(years=2),
            summer_start="05-16",
            summer_end="10-15",
            tariffs=[{"name": "標準用電時間電價 二段式時間電價", **_TARIFF_CONFIG}],
        )
        await ctx.execute_command(create_time_of_use_command)

        test_time_of_use = await ctx.execute_query(
            GetTimeOfUseQuery(date=create_time_of_use_command.start_date)
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/electricity_usage_analysis/time_of_use",
            params={"date": create_time_of_use_command.start_date.strftime("%Y-%m-%d")},
        )
    assert response.status_code == 200
    assert response.json() == {
        "id": str(test_time_of_use.id),
        "version": test_time_of_use.version,
        "currency": test_time_of_use.currency,
        "start_date": test_time_of_use.start_date.strftime("%Y-%m-%d"),
        "summer_start": test_time_of_use.summer_start,
        "summer_end": test_time_of_use.summer_end,
    }


@pytest.mark.asyncio
async def test_get_plant_areas(
    setup_user_for_electricity_usage_analysis: Callable[
        [], AsyncContextManager[TransactionContext]
    ],
    setup_plant_for_electricity_usage_analysis: PlantDto,
    setup_node_for_electricity_usage_analysis: NodeDto,
    setup_device_for_electricity_usage_analysis: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_usage_analysis() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/electricity_usage_analysis/plants/{setup_plant_for_electricity_usage_analysis.id}/areas"
        )
    assert response.status_code == 200
    actual_sorted = sorted(response.json(), key=lambda x: str(x["id"]))
    expected_sorted = sorted(
        [
            {
                "id": str(setup_node_for_electricity_usage_analysis.id),
                "name": setup_node_for_electricity_usage_analysis.name,
            },
            {
                "id": str(setup_device_for_electricity_usage_analysis.id),
                "name": setup_device_for_electricity_usage_analysis.name,
            },
        ],
        key=lambda x: str(x["id"]),
    )
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_hourly_fee_predict(
    setup_user_for_electricity_usage_analysis: Callable[
        [], AsyncContextManager[TransactionContext]
    ],
    setup_device_for_electricity_usage_analysis: DeviceDto,
    setup_sensor_tags_raw_data_electricity_usage_analysis: dict[GenericUUID, dict[datetime, float]],  # pyright: ignore[reportUnusedParameter]
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_usage_analysis() as ctx:
        metadata = ctx.metadata

        create_time_of_use_command = CreateTimeOfUseCommand(
            version=uuid.uuid4().hex,
            currency="NTD",
            start_date=date.today(),
            summer_start="05-16",
            summer_end="10-15",
            tariffs=[{"name": "標準用電時間電價 二段式時間電價", **_TARIFF_CONFIG}],
        )
        await ctx.execute_command(create_time_of_use_command)

        tariffs = await ctx.execute_query(
            GetTariffsQuery(date=create_time_of_use_command.start_date)
        )
        assert (
            test_tariff_id := next(
                (
                    tariff.id
                    for tariff in tariffs
                    if tariff.name == create_time_of_use_command.tariffs[0]["name"]
                )
            )
        )

        hourly_fee_predict = await ctx.execute_query(
            GetFeePredictQuery(
                start_date=create_time_of_use_command.start_date,
                end_date=create_time_of_use_command.start_date,
                tariff_id=test_tariff_id,
                area_ids=[setup_device_for_electricity_usage_analysis.id],
                group_type="hours",
            )
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/electricity_usage_analysis/get_hourly_fee_predict",
            params={
                "date": create_time_of_use_command.start_date.strftime("%Y-%m-%d"),
                "tariff_id": str(test_tariff_id),
                "area_ids": [str(setup_device_for_electricity_usage_analysis.id)],
            },
        )
    assert response.status_code == 200
    assert response.json() == [
        {
            "timestamp": item.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "price": item.price,
            "band": item.band,
        }
        for item in hourly_fee_predict
    ]


@pytest.mark.asyncio
async def test_get_demand_kw(
    setup_user_for_electricity_usage_analysis: Callable[
        [], AsyncContextManager[TransactionContext]
    ],
    setup_device_for_electricity_usage_analysis: DeviceDto,
    setup_sensor_tags_raw_data_electricity_usage_analysis: dict[GenericUUID, dict[datetime, float]],  # pyright: ignore[reportUnusedParameter]
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
) -> None:
    async with setup_user_for_electricity_usage_analysis() as ctx:
        metadata = ctx.metadata

        areas_demand_kw = await ctx.execute_query(
            GetDemandKwTrendQuery(
                start_at=datetime.combine(date.today(), datetime.min.time()),
                end_at=datetime.combine(date.today(), datetime.max.time()),
                area_ids=[setup_device_for_electricity_usage_analysis.id],
                group_type="hours",
            )
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/electricity_usage_analysis/get_demand_kw",
            params={
                "date": date.today().strftime("%Y-%m-%d"),
                "area_ids": [str(setup_device_for_electricity_usage_analysis.id)],
            },
        )
    assert response.status_code == 200

    mapping: defaultdict[datetime, dict[str, float | None]] = defaultdict(
        lambda: {"demand_kw": None, "kwh": None}
    )
    for area_demand_kw in areas_demand_kw:
        for demand_kw in area_demand_kw.demand_kw_list:
            if demand_kw.demand_kw is not None:
                mapping[demand_kw.timestamp]["demand_kw"] = max(
                    mapping[demand_kw.timestamp]["demand_kw"] or 0,
                    demand_kw.demand_kw,
                )
            if demand_kw.kwh is not None:
                mapping[demand_kw.timestamp]["kwh"] = (
                    mapping[demand_kw.timestamp]["kwh"] or 0
                ) + demand_kw.kwh
    assert response.json() == [
        {
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "demand_kw": value["demand_kw"],
            "kwh": value["kwh"],
        }
        for timestamp, value in sorted(mapping.items())
    ]
