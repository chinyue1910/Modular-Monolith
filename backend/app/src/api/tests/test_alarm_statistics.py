import uuid
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import AsyncContextManager, ContextManager

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider
from src.modules.alarm.application.commands import CheckAlertRulesCommand, CreateAlertRuleCommand
from src.modules.alarm.application.dtos import AlertRuleFormulaDto
from src.modules.alarm.application.queries import GetPlantAlertRecordsQuery
from src.modules.alarm.domain.value_objects import (
    AlertSeverity,
    ConditionStrategy,
    EvaluationType,
)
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
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="function")
async def setup_plant_for_alarm_statistics(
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


@pytest.fixture(scope="function")
async def setup_device_for_alarm_statistics(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_statistics: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = (
            f"{setup_plant_for_alarm_statistics.plant_uid}/{faker.random_int(min=1, max=100)}"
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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_alarm_statistics.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_alarm_statistics.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        for sensor_tag in sensor_tags:
            append_time_series_command = AppendTimeSeriesCommand(
                client_id=create_gateway_command.client_id,
                topic=sensor_tag.topic,
                timestamp=datetime.now(),
                value=150,
            )
            await ctx.execute_command(append_time_series_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_alarm_statistics.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="function")
async def setup_role_for_alarm_statistics(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_statistics: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            permissions=["alarm_statistics:view_page"],
            plant_ids=[setup_plant_for_alarm_statistics.id],
        )
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None
        return role


@pytest.fixture(scope="function")
def setup_user_for_alarm_statistics(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_alarm_statistics: RoleDto,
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
                role_ids=[setup_role_for_alarm_statistics.id],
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
async def test_get_plant_alert_records(
    setup_user_for_alarm_statistics: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_statistics: PlantDto,
    setup_device_for_alarm_statistics: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_statistics() as ctx:
        metadata = ctx.metadata

        create_alert_rule_command = CreateAlertRuleCommand(
            plant_id=setup_plant_for_alarm_statistics.id,
            name=uuid.uuid4().hex,
            code=uuid.uuid4().hex,
            message=uuid.uuid4().hex,
            alert_severity=AlertSeverity.high,
            active=True,
            auto_create_work_order=False,
            condition_strategy=ConditionStrategy.any,
            required_consecutive_occurrences=1,
            delay_between_notifications=1,
            formulas=[
                AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.threshold,
                    operator="gt",
                    value=faker.pyint(min_value=0, max_value=100),
                )
                for sensor_tag in setup_device_for_alarm_statistics.sensor_tags
            ],
        )
        await ctx.execute_command(create_alert_rule_command)

        check_alert_rules_command = CheckAlertRulesCommand()
        await ctx.execute_command(check_alert_rules_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        alert_records = await ctx.execute_query(
            GetPlantAlertRecordsQuery(plant_id=setup_plant_for_alarm_statistics.id)
        )
        assert (
            test_alert_record := next(
                (
                    alert_record
                    for alert_record in alert_records
                    if alert_record.code == create_alert_rule_command.code
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/alarm_statistics/alert_records",
            params={"plant_id": str(setup_plant_for_alarm_statistics.id)},
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_alert_record.id),
        "alert_severity": create_alert_rule_command.alert_severity.value,
        "message": create_alert_rule_command.message,
        "code": create_alert_rule_command.code,
        "plant_name": setup_plant_for_alarm_statistics.name,
        "observed_values": [
            {
                "device_name": setup_device_for_alarm_statistics.name,
                "data_type": sensor_tag.data_type,
                "value": float(150),
            }
            for sensor_tag in setup_device_for_alarm_statistics.sensor_tags
        ],
        "timestamp": test_alert_record.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
        "acked": False,
        "has_work_order": False,
        "acked_at": None,
        "acked_by_name": None,
        "acked_message": None,
        "alert_rule_description": " 或 ".join(
            [
                f"當 {sensor_tag.name} 值 {formula.operator_symbol} {Decimal(formula.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)} (容許誤差{Decimal(formula.percentage).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%)"
                if formula.evaluation_type == EvaluationType.threshold
                else f"當 {sensor_tag.name} 值 {formula.operator_symbol} {Decimal(formula.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}"
                for sensor_tag, formula in zip(
                    setup_device_for_alarm_statistics.sensor_tags,
                    create_alert_rule_command.formulas,
                )
            ]
        ),
    }


@pytest.mark.asyncio
async def test_get_devices(
    setup_user_for_alarm_statistics: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_statistics: PlantDto,
    setup_device_for_alarm_statistics: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_statistics() as ctx:
        metadata = ctx.metadata

        create_alert_rule_command = CreateAlertRuleCommand(
            plant_id=setup_plant_for_alarm_statistics.id,
            name=uuid.uuid4().hex,
            code=uuid.uuid4().hex,
            message=uuid.uuid4().hex,
            alert_severity=AlertSeverity.high,
            active=True,
            auto_create_work_order=False,
            condition_strategy=ConditionStrategy.any,
            required_consecutive_occurrences=1,
            delay_between_notifications=1,
            formulas=[
                AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.threshold,
                    operator="gt",
                    value=faker.pyint(min_value=0, max_value=100),
                )
                for sensor_tag in setup_device_for_alarm_statistics.sensor_tags
            ],
        )
        await ctx.execute_command(create_alert_rule_command)

        check_alert_rules_command = CheckAlertRulesCommand()
        await ctx.execute_command(check_alert_rules_command)

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/alarm_statistics/devices",
            params={"plant_id": str(setup_plant_for_alarm_statistics.id)},
        )
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(setup_device_for_alarm_statistics.id),
            "name": setup_device_for_alarm_statistics.name,
        }
    ]


@pytest.mark.asyncio
async def test_ack_alert_record(
    setup_user_for_alarm_statistics: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_statistics: PlantDto,
    setup_device_for_alarm_statistics: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_statistics() as ctx:
        metadata = ctx.metadata

        create_alert_rule_command = CreateAlertRuleCommand(
            plant_id=setup_plant_for_alarm_statistics.id,
            name=uuid.uuid4().hex,
            code=uuid.uuid4().hex,
            message=uuid.uuid4().hex,
            alert_severity=AlertSeverity.high,
            active=True,
            auto_create_work_order=False,
            condition_strategy=ConditionStrategy.any,
            required_consecutive_occurrences=1,
            delay_between_notifications=1,
            formulas=[
                AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.threshold,
                    operator="gt",
                    value=faker.pyint(min_value=0, max_value=100),
                )
                for sensor_tag in setup_device_for_alarm_statistics.sensor_tags
            ],
        )
        await ctx.execute_command(create_alert_rule_command)

        check_alert_rules_command = CheckAlertRulesCommand()
        await ctx.execute_command(check_alert_rules_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        alert_records = await ctx.execute_query(
            GetPlantAlertRecordsQuery(plant_id=setup_plant_for_alarm_statistics.id)
        )
        assert (
            test_alert_record_id := next(
                (
                    alert_record.id
                    for alert_record in alert_records
                    if alert_record.code == create_alert_rule_command.code
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            f"/alarm_statistics/alert_records/{test_alert_record_id}",
            json={
                "message": uuid.uuid4().hex,
                "create_work_order": False,
            },
        )
    assert response.status_code == 204
