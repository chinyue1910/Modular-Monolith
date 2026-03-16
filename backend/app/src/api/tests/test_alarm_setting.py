from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import AsyncContextManager, ContextManager
from decimal import Decimal, ROUND_HALF_UP
import uuid

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider
from src.modules.alarm.application.dtos import AlertRuleFormulaDto
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.modules.iot_infra.application.commands import (
    CreateDeviceCommand,
    CreateGatewayCommand,
    CreatePlantCommand,
    CreateSensorTagCommand,
)
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.iot_infra.application.dtos import DeviceDto, PlantDto
from src.modules.iot_infra.application.queries import (
    GetPlantDevicesQuery,
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
)
from src.modules.alarm.application.commands import CreateAlertRuleCommand
from src.modules.alarm.application.queries import GetPlantAlertRulesQuery
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum
from src.modules.alarm.domain.value_objects import (
    AlertSeverity,
    ConditionStrategy,
    EvaluationType,
)
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_alarm_setting(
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
async def setup_device_for_alarm_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = (
            f"{setup_plant_for_alarm_setting.plant_uid}/{faker.random_int(min=1, max=100)}"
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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_alarm_setting.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_alarm_setting.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_alarm_setting.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_role_for_alarm_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            permissions=[
                "alarm_setting:view_page",
                "alarm_setting:create_alert_rule",
                "alarm_setting:update_alert_rule",
                "alarm_setting:delete_alert_rule",
                "alarm_setting:update_plant_notification",
            ],
            plant_ids=[setup_plant_for_alarm_setting.id],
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
def setup_user_for_alarm_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_alarm_setting: RoleDto,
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
                role_ids=[setup_role_for_alarm_setting.id],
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
async def test_get_device_types(
    setup_user_for_alarm_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get("/alarm_setting/device_types")
    assert response.status_code == 200
    assert response.json() == [
        {
            "en_name": device_type.en_name,
            "zh_name": device_type.zh_name,
            "required_attributes": [],
        }
        for device_type in DeviceTypeRegistry.get_all_device_types()
    ]


@pytest.mark.asyncio
async def test_get_plant_alert_rules(
    setup_user_for_alarm_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
    setup_device_for_alarm_setting: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_setting() as ctx:
        metadata = ctx.metadata

        create_alert_rule_command = CreateAlertRuleCommand(
            plant_id=setup_plant_for_alarm_setting.id,
            name=uuid.uuid4().hex,
            code=uuid.uuid4().hex,
            message=uuid.uuid4().hex,
            alert_severity=AlertSeverity.high,
            active=False,
            auto_create_work_order=False,
            condition_strategy=ConditionStrategy.all,
            required_consecutive_occurrences=1,
            delay_between_notifications=1,
            formulas=[
                AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.threshold,
                    operator=faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                    value=faker.pyint(min_value=0, max_value=100),
                    percentage=faker.pyint(min_value=0, max_value=100),
                )
                if faker.boolean()
                else AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.deviation,
                    operator=faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                    value=faker.pyint(min_value=0, max_value=100),
                    offset=faker.pyint(min_value=5, max_value=60),
                )
                for sensor_tag in setup_device_for_alarm_setting.sensor_tags
            ],
        )
        await ctx.execute_command(create_alert_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        alert_rules = await ctx.execute_query(
            GetPlantAlertRulesQuery(plant_id=setup_plant_for_alarm_setting.id)
        )
        assert (
            test_alert_rule_id := next(
                (
                    alert_rule.id
                    for alert_rule in alert_rules
                    if alert_rule.code == create_alert_rule_command.code
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/alarm_setting/alert_rules", params={"plant_id": str(setup_plant_for_alarm_setting.id)}
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_alert_rule_id),
        "name": create_alert_rule_command.name,
        "alert_severity": create_alert_rule_command.alert_severity.value,
        "code": create_alert_rule_command.code,
        "description": " 且 ".join(
            [
                f"當 {sensor_tag.name} 值 {formula.operator_symbol} {Decimal(formula.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)} (容許誤差{Decimal(formula.percentage).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%)"
                if formula.evaluation_type == EvaluationType.threshold
                else f"當 {sensor_tag.name} 值 {formula.operator_symbol} {Decimal(formula.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}"
                for sensor_tag, formula in zip(
                    setup_device_for_alarm_setting.sensor_tags,
                    create_alert_rule_command.formulas,
                )
            ]
        ),
        "active": create_alert_rule_command.active,
    }


@pytest.mark.asyncio
async def test_get_alert_rule_detail(
    setup_user_for_alarm_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
    setup_device_for_alarm_setting: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_setting() as ctx:
        metadata = ctx.metadata

        create_alert_rule_command = CreateAlertRuleCommand(
            plant_id=setup_plant_for_alarm_setting.id,
            name=uuid.uuid4().hex,
            code=uuid.uuid4().hex,
            message=uuid.uuid4().hex,
            alert_severity=AlertSeverity.high,
            active=False,
            auto_create_work_order=False,
            condition_strategy=ConditionStrategy.all,
            required_consecutive_occurrences=1,
            delay_between_notifications=1,
            formulas=[
                AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.threshold,
                    operator=faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                    value=faker.pyint(min_value=0, max_value=100),
                    percentage=faker.pyint(min_value=0, max_value=100),
                )
                if faker.boolean()
                else AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.deviation,
                    operator=faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                    value=faker.pyint(min_value=0, max_value=100),
                    offset=faker.pyint(min_value=5, max_value=60),
                )
                for sensor_tag in setup_device_for_alarm_setting.sensor_tags
            ],
        )
        await ctx.execute_command(create_alert_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        alert_rules = await ctx.execute_query(
            GetPlantAlertRulesQuery(plant_id=setup_plant_for_alarm_setting.id)
        )
        assert (
            alert_rule_id := next(
                (
                    alert_rule.id
                    for alert_rule in alert_rules
                    if alert_rule.code == create_alert_rule_command.code
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.get(f"/alarm_setting/alert_rules/{alert_rule_id}")
    assert response.status_code == 200
    assert response.json() == {
        "id": str(alert_rule_id),
        "name": create_alert_rule_command.name,
        "alert_severity": create_alert_rule_command.alert_severity.value,
        "code": create_alert_rule_command.code,
        "description": " 且 ".join(
            [
                f"當 {sensor_tag.name} 值 {formula.operator_symbol} {Decimal(formula.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)} (容許誤差{Decimal(formula.percentage).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%)"
                if formula.evaluation_type == EvaluationType.threshold
                else f"當 {sensor_tag.name} 值 {formula.operator_symbol} {Decimal(formula.value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}"
                for sensor_tag, formula in zip(
                    setup_device_for_alarm_setting.sensor_tags,
                    create_alert_rule_command.formulas,
                )
            ]
        ),
        "active": create_alert_rule_command.active,
        "message": create_alert_rule_command.message,
        "auto_create_work_order": create_alert_rule_command.auto_create_work_order,
        "condition_strategy": create_alert_rule_command.condition_strategy,
        "required_consecutive_occurrences": create_alert_rule_command.required_consecutive_occurrences,
        "delay_between_notifications": create_alert_rule_command.delay_between_notifications,
        "formulas": [
            {
                "sensor_tag_id": str(formula.sensor_tag_id),
                "evaluation_type": formula.evaluation_type.value,
                "operator": formula.operator,
                "value": float(formula.value),
                "percentage": float(formula.percentage),
                "offset": formula.offset,
            }
            for formula in create_alert_rule_command.formulas
        ],
    }


@pytest.mark.asyncio
async def test_get_plant_sensor_tags(
    setup_user_for_alarm_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
    setup_device_for_alarm_setting: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/alarm_setting/plants/{setup_plant_for_alarm_setting.id}/sensor_tags"
        )
    assert response.status_code == 200

    actual_sorted = sorted(response.json(), key=lambda x: str(x["id"]))
    expected_sorted = sorted(
        [
            {
                "id": str(sensor_tag.id),
                "name": sensor_tag.name,
                "data_type": sensor_tag.data_type,
                "topic": sensor_tag.topic,
            }
            for sensor_tag in setup_device_for_alarm_setting.sensor_tags
        ],
        key=lambda x: str(x["id"]),
    )
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_create_alert_rule(
    setup_user_for_alarm_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
    setup_device_for_alarm_setting: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            f"/alarm_setting/plants/{setup_plant_for_alarm_setting.id}/alert_rules",
            json={
                "name": uuid.uuid4().hex,
                "alert_severity": faker.random_element(AlertSeverity),
                "code": uuid.uuid4().hex,
                "active": False,
                "message": uuid.uuid4().hex,
                "auto_create_work_order": False,
                "condition_strategy": faker.random_element(ConditionStrategy),
                "required_consecutive_occurrences": faker.pyint(min_value=1, max_value=10),
                "delay_between_notifications": faker.pyint(min_value=1, max_value=10),
                "formulas": [
                    {
                        "sensor_tag_id": str(sensor_tag.id),
                        "evaluation_type": EvaluationType.threshold,
                        "operator": faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                        "value": faker.pyint(min_value=0, max_value=100),
                        "percentage": faker.pyint(min_value=0, max_value=100),
                    }
                    if faker.boolean()
                    else {
                        "sensor_tag_id": str(sensor_tag.id),
                        "evaluation_type": EvaluationType.deviation,
                        "operator": faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                        "value": faker.pyint(min_value=0, max_value=100),
                        "offset": faker.pyint(min_value=5, max_value=60),
                    }
                    for sensor_tag in setup_device_for_alarm_setting.sensor_tags
                ],
            },
        )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_update_alert_rule(
    setup_user_for_alarm_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
    setup_device_for_alarm_setting: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_setting() as ctx:
        metadata = ctx.metadata

        create_alert_rule_command = CreateAlertRuleCommand(
            plant_id=setup_plant_for_alarm_setting.id,
            name=uuid.uuid4().hex,
            code=uuid.uuid4().hex,
            message=uuid.uuid4().hex,
            alert_severity=AlertSeverity.high,
            active=False,
            auto_create_work_order=False,
            condition_strategy=ConditionStrategy.all,
            required_consecutive_occurrences=1,
            delay_between_notifications=1,
            formulas=[
                AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.threshold,
                    operator=faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                    value=faker.pyint(min_value=0, max_value=100),
                    percentage=faker.pyint(min_value=0, max_value=100),
                )
                if faker.boolean()
                else AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.deviation,
                    operator=faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                    value=faker.pyint(min_value=0, max_value=100),
                    offset=faker.pyint(min_value=5, max_value=60),
                )
                for sensor_tag in setup_device_for_alarm_setting.sensor_tags
            ],
        )
        await ctx.execute_command(create_alert_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        alert_rules = await ctx.execute_query(
            GetPlantAlertRulesQuery(plant_id=setup_plant_for_alarm_setting.id)
        )

        assert (
            test_alert_rule_id := next(
                (
                    alert_rule.id
                    for alert_rule in alert_rules
                    if alert_rule.code == create_alert_rule_command.code
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.patch(
            f"/alarm_setting/alert_rules/{test_alert_rule_id}",
            json={
                "name": uuid.uuid4().hex,
                "alert_severity": faker.random_element(AlertSeverity),
                "code": uuid.uuid4().hex,
                "active": False,
                "message": uuid.uuid4().hex,
                "auto_create_work_order": False,
                "condition_strategy": faker.random_element(ConditionStrategy),
                "required_consecutive_occurrences": faker.pyint(min_value=1, max_value=10),
                "delay_between_notifications": faker.pyint(min_value=1, max_value=10),
                "formulas": [
                    {
                        "sensor_tag_id": str(sensor_tag.id),
                        "evaluation_type": EvaluationType.threshold,
                        "operator": faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                        "value": faker.pyint(min_value=0, max_value=100),
                        "percentage": faker.pyint(min_value=0, max_value=100),
                    }
                    if faker.boolean()
                    else {
                        "sensor_tag_id": str(sensor_tag.id),
                        "evaluation_type": EvaluationType.deviation,
                        "operator": faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                        "value": faker.pyint(min_value=0, max_value=100),
                        "offset": faker.pyint(min_value=5, max_value=60),
                    }
                    for sensor_tag in setup_device_for_alarm_setting.sensor_tags
                ],
            },
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_alert_rule(
    setup_user_for_alarm_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
    setup_device_for_alarm_setting: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_setting() as ctx:
        metadata = ctx.metadata

        create_alert_rule_command = CreateAlertRuleCommand(
            plant_id=setup_plant_for_alarm_setting.id,
            name=uuid.uuid4().hex,
            code=uuid.uuid4().hex,
            message=uuid.uuid4().hex,
            alert_severity=AlertSeverity.high,
            active=False,
            auto_create_work_order=False,
            condition_strategy=ConditionStrategy.all,
            required_consecutive_occurrences=1,
            delay_between_notifications=1,
            formulas=[
                AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.threshold,
                    operator=faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                    value=faker.pyint(min_value=0, max_value=100),
                    percentage=faker.pyint(min_value=0, max_value=100),
                )
                if faker.boolean()
                else AlertRuleFormulaDto(
                    sensor_tag_id=sensor_tag.id,
                    evaluation_type=EvaluationType.deviation,
                    operator=faker.random_element(["gt", "ge", "eq", "le", "lt"]),
                    value=faker.pyint(min_value=0, max_value=100),
                    offset=faker.pyint(min_value=5, max_value=60),
                )
                for sensor_tag in setup_device_for_alarm_setting.sensor_tags
            ],
        )
        await ctx.execute_command(create_alert_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        alert_rules = await ctx.execute_query(
            GetPlantAlertRulesQuery(plant_id=setup_plant_for_alarm_setting.id)
        )

        assert (
            test_alert_rule_id := next(
                (
                    alert_rule.id
                    for alert_rule in alert_rules
                    if alert_rule.code == create_alert_rule_command.code
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.delete(f"/alarm_setting/alert_rules/{test_alert_rule_id}")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_get_plant_notification(
    setup_user_for_alarm_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/alarm_setting/plants/{setup_plant_for_alarm_setting.id}/notification"
        )
    assert response.status_code == 200
    assert response.json() == {
        "id": str(setup_plant_for_alarm_setting.id),
        "email_notify": False,
        "line_notify": False,
    }


@pytest.mark.asyncio
async def test_update_plant_notification(
    setup_user_for_alarm_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_alarm_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_alarm_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.put(
            f"/alarm_setting/plants/{setup_plant_for_alarm_setting.id}/notification",
            json={
                "email_notify": faker.boolean(),
                "line_notify": faker.boolean(),
            },
        )
    assert response.status_code == 204
