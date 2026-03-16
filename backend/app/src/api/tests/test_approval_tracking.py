from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncContextManager, ContextManager
import uuid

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
    CreatePlantCommand,
    CreateSensorTagCommand,
)
from src.modules.work_order.domain.events import MaintenanceRuleCreatedEvent
from src.modules.iot_infra.application.dtos import DeviceDto, PlantDto
from src.modules.iot_infra.application.queries import (
    GetPlantDevicesQuery,
    GetPlantSensorTagsQuery,
    GetPlantsQuery,
)
from src.modules.work_order.application.queries import (
    GetPlantUnderReviewMaintenanceRulesQuery,
    GetPlantRejectedMaintenanceRulesQuery,
    GetPlantWorkOrdersQuery,
    GetPlantApprovedMaintenanceRulesQuery,
    GetPlantCancelledMaintenanceRulesQuery,
    GetMaintenanceRuleAuditLogsQuery,
)
from src.modules.work_order.application.commands import (
    RevokeMaintenanceRuleCommand,
    RejectMaintenanceRuleCommand,
    CancelMaintenanceRuleCommand,
    CancelWorkOrderCommand,
)
from src.modules.work_order.application.commands import CreateMaintenanceRuleCommand
from src.modules.work_order.domain.value_objects import (
    EndRuleType,
    IntervalUnit,
    RecurrenceType,
    WorkOrderType,
)
from src.seedwork.domain.registries import DeviceTypeRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_approval_tracking(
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
async def setup_device_for_approval_tracking(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
) -> DeviceDto:
    async with create_transaction_context("root") as ctx:
        sensor_tag_attributes = list(
            DeviceTypeRegistry.get_by_type(DeviceTypeEnum.power_meter).required_attributes.keys()
        )

        topic_prefix = (
            f"{setup_plant_for_approval_tracking.plant_uid}/{faker.random_int(min=1, max=100)}"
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
            GetPlantSensorTagsQuery(plant_id=setup_plant_for_approval_tracking.id)
        )
        sensor_tags = [
            sensor_tag for sensor_tag in sensor_tags if sensor_tag.topic.startswith(topic_prefix)
        ]

        create_device_command = CreateDeviceCommand(
            plant_id=setup_plant_for_approval_tracking.id,
            name=uuid.uuid4().hex,
            device_type=DeviceTypeEnum.power_meter,
            sensor_tag_metadata={
                sensor_tag.id: sensor_tag.topic.split("/")[-1] for sensor_tag in sensor_tags
            },
        )
        await ctx.execute_command(create_device_command)

    async with create_transaction_context("root") as ctx:
        devices = await ctx.execute_query(
            GetPlantDevicesQuery(plant_id=setup_plant_for_approval_tracking.id)
        )
        assert (
            device := next(
                (device for device in devices if device.name == create_device_command.name), None
            )
        ) is not None

        return device


@pytest.fixture(scope="module")
async def setup_role_for_approval_tracking(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=uuid.uuid4().hex,
            permissions=[
                "approval_tracking:view_page",
                "approval_tracking:create_maintenance_rule",
                "approval_tracking:update_maintenance_rule",
                "approval_tracking:delete_maintenance_rule",
                "approval_tracking:update_plant_notification",
            ],
            plant_ids=[setup_plant_for_approval_tracking.id],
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
def setup_user_for_approval_tracking(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_approval_tracking: RoleDto,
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
                role_ids=[setup_role_for_approval_tracking.id],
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
async def test_get_devices(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.get("/approval_tracking/devices")
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(setup_device_for_approval_tracking.id),
            "name": setup_device_for_approval_tracking.name,
        }
    ]


@pytest.mark.asyncio
async def test_get_under_review_maintenance_rules(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantUnderReviewMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule := next(
                (
                    maintenance_rule
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/approval_tracking/maintenance_rules/under_review",
            params={"search": create_maintenance_rule_command.title},
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_maintenance_rule.id),
        "title": create_maintenance_rule_command.title,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_approval_tracking.name,
        "created_at": test_maintenance_rule.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "is_overdue": False,
    }


@pytest.mark.asyncio
async def test_get_rejected_maintenance_rules(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantUnderReviewMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule_id := next(
                (
                    maintenance_rule.id
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

    async with create_transaction_context("root") as ctx:
        reject_maintenance_rule_command = RejectMaintenanceRuleCommand(
            maintenance_rule_id=test_maintenance_rule_id,
            message=uuid.uuid4().hex,
        )
        await ctx.execute_command(reject_maintenance_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantRejectedMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule := next(
                (
                    maintenance_rule
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/approval_tracking/maintenance_rules/rejected",
            params={"search": create_maintenance_rule_command.title},
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_maintenance_rule.id),
        "rejected_message": reject_maintenance_rule_command.message,
        "title": create_maintenance_rule_command.title,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_approval_tracking.name,
        "created_at": test_maintenance_rule.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "reviewed_at": test_maintenance_rule.reviewed_at.strftime("%Y-%m-%d %H:%M:%S")
        if test_maintenance_rule.reviewed_at
        else None,
        "is_overdue": False,
    }


@pytest.mark.asyncio
async def test_get_draft_maintenance_rules(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantUnderReviewMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule := next(
                (
                    maintenance_rule
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

        revoke_maintenance_rule_command = RevokeMaintenanceRuleCommand(
            maintenance_rule_id=test_maintenance_rule.id,
        )
        await ctx.execute_command(revoke_maintenance_rule_command)

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            "/approval_tracking/maintenance_rules/draft",
            params={"search": create_maintenance_rule_command.title},
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_maintenance_rule.id),
        "title": create_maintenance_rule_command.title,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_approval_tracking.name,
        "created_at": test_maintenance_rule.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "is_overdue": False,
    }


@pytest.mark.asyncio
async def test_get_approved_maintenance_rules(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantApprovedMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule := next(
                (
                    maintenance_rule
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.get(
            "/approval_tracking/maintenance_rules/approved",
            params={"search": create_maintenance_rule_command.title},
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_maintenance_rule.id),
        "title": create_maintenance_rule_command.title,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_approval_tracking.name,
        "created_at": test_maintenance_rule.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "reviewed_at": test_maintenance_rule.reviewed_at.strftime("%Y-%m-%d %H:%M:%S")
        if test_maintenance_rule.reviewed_at
        else None,
    }


@pytest.mark.asyncio
async def test_get_cancelled_maintenance_rules(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantApprovedMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule_id := next(
                (
                    maintenance_rule.id
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

        cancel_maintenance_rule_command = CancelMaintenanceRuleCommand(
            maintenance_rule_id=test_maintenance_rule_id,
            message=uuid.uuid4().hex,
        )
        await ctx.execute_command(cancel_maintenance_rule_command)

        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.info,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

        cancel_work_order_command = CancelWorkOrderCommand(
            work_order_id=test_work_order_id, message=uuid.uuid4().hex
        )
        await ctx.execute_command(cancel_work_order_command)

    async with create_transaction_context("root") as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantCancelledMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule := next(
                (
                    maintenance_rule
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.get(
            "/approval_tracking/maintenance_rules/cancelled",
            params={"search": create_maintenance_rule_command.title},
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_maintenance_rule.id),
        "title": create_maintenance_rule_command.title,
        "info": create_maintenance_rule_command.info,
        "device_name": setup_device_for_approval_tracking.name,
        "cancelled_work_orders": 1,
        "remain_status": "terminated",
        "cancelled_at": test_maintenance_rule.cancelled_at.strftime("%Y-%m-%d %H:%M:%S")
        if test_maintenance_rule.cancelled_at
        else None,
    }


@pytest.mark.asyncio
async def test_get_cancelled_maintenance_rule_detail(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantApprovedMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule_id := next(
                (
                    maintenance_rule.id
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

        cancel_maintenance_rule_command = CancelMaintenanceRuleCommand(
            maintenance_rule_id=test_maintenance_rule_id,
            message=uuid.uuid4().hex,
        )
        await ctx.execute_command(cancel_maintenance_rule_command)

        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.info,
            )
        )
        assert (
            test_work_order_id := next(
                (
                    work_order.id
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

        cancel_work_order_command = CancelWorkOrderCommand(
            work_order_id=test_work_order_id,
            message=uuid.uuid4().hex,
        )
        await ctx.execute_command(cancel_work_order_command)

    async with create_transaction_context("root") as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantCancelledMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule := next(
                (
                    maintenance_rule
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

        work_orders = await ctx.execute_query(
            GetPlantWorkOrdersQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.info,
            )
        )
        assert (
            test_work_order := next(
                (
                    work_order
                    for work_order in work_orders
                    if work_order.info == create_maintenance_rule_command.info
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.get(
            f"/approval_tracking/maintenance_rules/{test_maintenance_rule_id}/cancelled_info",
        )
    assert response.status_code == 200
    assert response.json() == {
        "id": str(test_maintenance_rule_id),
        "title": create_maintenance_rule_command.title,
        "reccurrence_type": None,
        "remain_status": "terminated",
        "cancelled_at": test_maintenance_rule.cancelled_at.strftime("%Y-%m-%d %H:%M:%S")
        if test_maintenance_rule.cancelled_at
        else None,
        "cancelled_message": cancel_maintenance_rule_command.message,
        "canceller": metadata["name"],
        "cancelled_work_orders": [
            {
                "id": str(test_work_order_id),
                "device_name": setup_device_for_approval_tracking.name,
                "dispatched_at": datetime.combine(
                    create_maintenance_rule_command.start_at,
                    create_maintenance_rule_command.dispatched_at,
                ).strftime("%Y-%m-%d %H:%M:%S"),
                "cancelled_at": test_work_order.cancelled_at.strftime("%Y-%m-%d %H:%M:%S")
                if test_work_order.cancelled_at
                else None,
                "canceller": metadata["name"],
                "cancelled_message": cancel_work_order_command.message,
            }
        ],
    }


@pytest.mark.asyncio
async def get_maintenance_rule_detail(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_device_for_approval_tracking: DeviceDto,
    setup_plant_for_approval_tracking: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with create_transaction_context("root") as ctx:
        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
            recurrence_type=RecurrenceType.interval_days,
            recurrence_period=1,
            recurrence_unit=IntervalUnit.days,
            end_rule_type=EndRuleType.times,
            end_rule_value=1,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context("root") as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantApprovedMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule_id := next(
                (
                    maintenance_rule.id
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

    with create_api_client("root") as client:
        response = await client.get(
            f"/approval_tracking/maintenance_rules/{test_maintenance_rule_id}",
        )
    assert response.status_code == 200
    assert response.json() == {
        "id": str(test_maintenance_rule_id),
        "title": create_maintenance_rule_command.title,
        "info": create_maintenance_rule_command.info,
        "device_id": str(setup_device_for_approval_tracking.id),
        "device_name": setup_device_for_approval_tracking.name,
        "plant_name": setup_plant_for_approval_tracking.name,
        "remark": create_maintenance_rule_command.remark,
        "recurrence_type": create_maintenance_rule_command.recurrence_type,
        "recurrence_period": create_maintenance_rule_command.recurrence_period,
        "recurrence_unit": create_maintenance_rule_command.recurrence_unit,
        "start_at": create_maintenance_rule_command.start_at,
        "end_rule_type": create_maintenance_rule_command.end_rule_type,
        "end_rule_value": create_maintenance_rule_command.end_rule_value,
        "dispatched_at": create_maintenance_rule_command.dispatched_at,
    }


@pytest.mark.asyncio
async def get_maintenance_rule_audit_logs(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_device_for_approval_tracking: DeviceDto,
    setup_plant_for_approval_tracking: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantApprovedMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule_id := next(
                (
                    maintenance_rule.id
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

        audit_logs = await ctx.execute_query(
            GetMaintenanceRuleAuditLogsQuery(maintenance_rule_id=test_maintenance_rule_id)
        )

    with create_api_client(metadata["account"]) as client:
        response = await client.get(
            f"/approval_tracking/maintenance_rules/{test_maintenance_rule_id}/audit_logs",
        )
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(audit_log.id),
            "action": MaintenanceRuleCreatedEvent.__name__,
            "occurred_on": audit_log.occurred_on.strftime("%Y-%m-%d %H:%M:%S"),
            "occurred_by": metadata["name"],
            "reason": None,
        }
        for audit_log in audit_logs
    ]


@pytest.mark.asyncio
async def test_create_maintenance_rule(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            "/approval_tracking/maintenance_rules",
            json={
                "title": uuid.uuid4().hex,
                "info": uuid.uuid4().hex,
                "device_id": str(setup_device_for_approval_tracking.id),
                "remark": uuid.uuid4().hex,
                "start_at": datetime.now().strftime("%Y-%m-%d"),
                "dispatched_at": datetime.now().strftime("%H:%M:%S"),
                "recurrence_type": RecurrenceType.interval_days,
                "recurrence_period": 1,
                "recurrence_unit": IntervalUnit.days,
                "end_rule_type": EndRuleType.times,
                "end_rule_value": 1,
            },
        )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_maintenance_work_order(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            "/approval_tracking/work_orders",
            json={
                "info": uuid.uuid4().hex,
                "device_id": str(setup_device_for_approval_tracking.id),
                "remark": uuid.uuid4().hex,
                "start_at": datetime.now().strftime("%Y-%m-%d"),
                "dispatched_at": datetime.now().strftime("%H:%M:%S"),
            },
        )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_revoke_maintenance_rule(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantUnderReviewMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule_id := next(
                (
                    maintenance_rule.id
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            f"/approval_tracking/maintenance_rules/{test_maintenance_rule_id}/revoke"
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_update_maintenance_rule(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantUnderReviewMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule_id := next(
                (
                    maintenance_rule.id
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

        revoke_maintenance_rule_command = RevokeMaintenanceRuleCommand(
            maintenance_rule_id=test_maintenance_rule_id,
        )
        await ctx.execute_command(revoke_maintenance_rule_command)

    with create_api_client(metadata["account"]) as client:
        response = await client.patch(
            f"/approval_tracking/maintenance_rules/{test_maintenance_rule_id}",
            json={
                "title": uuid.uuid4().hex,
                "info": uuid.uuid4().hex,
                "device_id": str(setup_device_for_approval_tracking.id),
                "remark": uuid.uuid4().hex,
                "start_at": datetime.now().strftime("%Y-%m-%d"),
                "dispatched_at": datetime.now().strftime("%H:%M:%S"),
                "recurrence_period": 1,
                "recurrence_unit": IntervalUnit.days,
                "end_rule_type": EndRuleType.times,
                "end_rule_value": 1,
            },
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_resubmit_maintenance_rule(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantUnderReviewMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule_id := next(
                (
                    maintenance_rule.id
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

        revoke_maintenance_rule_command = RevokeMaintenanceRuleCommand(
            maintenance_rule_id=test_maintenance_rule_id,
        )
        await ctx.execute_command(revoke_maintenance_rule_command)

    with create_api_client(metadata["account"]) as client:
        response = await client.post(
            f"/approval_tracking/maintenance_rules/{test_maintenance_rule_id}/resubmit"
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_maintenance_rule(
    setup_user_for_approval_tracking: Callable[[], AsyncContextManager[TransactionContext]],
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_approval_tracking: PlantDto,
    setup_device_for_approval_tracking: DeviceDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_approval_tracking() as ctx:
        metadata = ctx.metadata

        create_maintenance_rule_command = CreateMaintenanceRuleCommand(
            title=uuid.uuid4().hex,
            info=uuid.uuid4().hex,
            work_order_type=WorkOrderType.maintenance,
            start_at=datetime.now().date(),
            dispatched_at=datetime.now().time(),
            device_id=setup_device_for_approval_tracking.id,
            remark=uuid.uuid4().hex,
        )
        await ctx.execute_command(create_maintenance_rule_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        maintenance_rules = await ctx.execute_query(
            GetPlantUnderReviewMaintenanceRulesQuery(
                plant_id=setup_plant_for_approval_tracking.id,
                search=create_maintenance_rule_command.title,
            )
        )
        assert (
            test_maintenance_rule_id := next(
                (
                    maintenance_rule.id
                    for maintenance_rule in maintenance_rules
                    if maintenance_rule.title == create_maintenance_rule_command.title
                ),
                None,
            )
        ) is not None

        revoke_maintenance_rule_command = RevokeMaintenanceRuleCommand(
            maintenance_rule_id=test_maintenance_rule_id,
        )
        await ctx.execute_command(revoke_maintenance_rule_command)

    with create_api_client(metadata["account"]) as client:
        response = await client.delete(
            f"/approval_tracking/maintenance_rules/{test_maintenance_rule_id}"
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_get_plant_notification(
    setup_plant_for_approval_tracking: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    with create_api_client("root") as client:
        response = await client.get(
            f"/approval_tracking/plants/{setup_plant_for_approval_tracking.id}/notification"
        )
    assert response.status_code == 200
    assert response.json() == {
        "id": str(setup_plant_for_approval_tracking.id),
        "email_notify": False,
        "line_notify": False,
        "reject_notify": False,
        "dispatch_notify": False,
        "dispatch_offset_minutes": None,
        "dispatch_notify_at": None,
        "overdue_notify": False,
        "overdue_offset_minutes": None,
        "overdue_notify_at": None,
        "cancel_notify": False,
    }


@pytest.mark.asyncio
async def test_update_plant_notification(
    setup_plant_for_approval_tracking: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    with create_api_client("root") as client:
        response = await client.put(
            f"/approval_tracking/plants/{setup_plant_for_approval_tracking.id}/notification",
            json={
                "email_notify": True,
                "line_notify": True,
                "reject_notify": True,
                "dispatch_notify": True,
                "dispatch_offset_minutes": 10,
                "dispatch_notify_at": datetime.now().strftime("%H:%M:%S"),
                "overdue_notify": True,
                "overdue_offset_minutes": 20,
                "overdue_notify_at": datetime.now().strftime("%H:%M:%S"),
                "cancel_notify": True,
            },
        )
    assert response.status_code == 204
