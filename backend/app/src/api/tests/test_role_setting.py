from collections.abc import AsyncGenerator, Callable
from typing import Any

import pytest
from httpx import AsyncClient
from src.conftest import FakeCacheProvider, FakeEmailProvider, FakeNotifyProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.queries import GetCreatedRolesQuery, GetRoleQuery
from src.modules.iot_infra.application.queries import GetPlantsQuery
from src.seedwork.infrastructure import Application
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.identity.application.dtos import RoleDto, UserDto
from src.modules.identity.domain.value_objects import AlarmLevel
from src.seedwork.domain.exceptions import BusinessRuleValidationException


@pytest.fixture(scope="module")
async def setup_role_setting(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    fake_cache_provider: FakeCacheProvider,
) -> AsyncGenerator[dict[str, Any], None]:
    roles: list[RoleDto] = []
    async for app in create_app("root"):
        roles = await app.execute(GetCreatedRolesQuery())
        command = CreateUserCommand(
            account="user1",
            name="user1",
            email="user1@example.com",
            password="a1234567",
            role_ids=[role.id for role in roles],
        )
        await app.execute(command)

    async for app in create_app("user1"):
        email_verification_code = fake_cache_provider.get("email_verification:user1@example.com")
        assert email_verification_code is not None
        command = VerifyEmailCommand(code=email_verification_code)
        await app.execute(command)

    yield {
        "account": "user1",
        "email": "user1@example.com",
        "roles": [
            {
                "id": role.id,
                "name": role.name,
                "permissions": role.permissions,
                "plants": role.plants,
                "scadas": role.scadas,
            }
            for role in roles
        ],
    }


@pytest.fixture(scope="module")
async def setup_role_setting_create(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    setup_role_setting: dict[str, Any],
) -> AsyncGenerator[dict[str, Any], None]:
    role1: RoleDto | None = None

    async for app in create_app(setup_role_setting["account"]):
        command = CreateRoleCommand(
            name="role1",
            active=True,
            permissions=[
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting["roles"][0]["permissions"]
            ],
            plant_ids=[plant.id for plant in setup_role_setting["roles"][0]["plants"]],
            scada_ids=[scada.id for scada in setup_role_setting["roles"][0]["scadas"]],
        )
        await app.execute(command)
        created_roles = await app.execute(GetCreatedRolesQuery())
        role1 = next((role for role in created_roles if role.name == "role1"))

    assert role1 is not None
    yield {
        "id": role1.id,
        "creator": setup_role_setting["account"],
        "name": role1.name,
        "active": role1.active,
        "permissions": role1.permissions,
        "plants": role1.plants,
        "scadas": role1.scadas,
    }


@pytest.fixture(scope="module")
async def role_setting_client(
    create_api_client: Callable[[str], AsyncClient], setup_role_setting: dict[str, Any]
) -> AsyncGenerator[AsyncClient, None]:
    async with create_api_client(setup_role_setting["account"]) as client:
        yield client


@pytest.mark.asyncio
async def test_get_all_created_roles(
    role_setting_client: AsyncClient, setup_role_setting_create: dict[str, Any]
):
    response = await role_setting_client.get("/role_setting/created_roles")
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == str(setup_role_setting_create["id"])
    assert response.json()["items"][0]["name"] == setup_role_setting_create["name"]
    assert response.json()["items"][0]["active"] == setup_role_setting_create["active"]
    assert response.json()["items"][0]["creator"] == setup_role_setting_create["creator"]


@pytest.mark.asyncio
async def test_get_role_invalid_id(
    role_setting_client: AsyncClient, setup_role_setting_create: dict[str, Any]
):
    response = await role_setting_client.get(f"/role_setting/roles/{str(GenericUUID.next_id())}")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_get_role_by_id(
    role_setting_client: AsyncClient, setup_role_setting_create: dict[str, Any]
):
    response = await role_setting_client.get(
        f"/role_setting/roles/{setup_role_setting_create['id']}"
    )
    assert response.status_code == 200
    assert response.json()["id"] == str(setup_role_setting_create["id"])
    assert response.json()["name"] == setup_role_setting_create["name"]
    assert response.json()["active"] == setup_role_setting_create["active"]
    assert response.json()["creator"] == setup_role_setting_create["creator"]

    actual_sorted = sorted(response.json()["permissions"], key=lambda x: x["operation_en"])
    expected_sorted = sorted(
        [
            {
                "operation_en": permission.operation_en_name,
                "operation_zh": permission.operation_zh_name,
                "item_en_name": permission.module_item_en_name,
                "item_zh_name": permission.module_item_zh_name,
                "module_en_name": permission.module_en_name,
                "module_zh_name": permission.module_zh_name,
            }
            for permission in setup_role_setting_create["permissions"]
        ],
        key=lambda x: x["operation_en"],
    )
    assert actual_sorted == expected_sorted

    actual_sorted = sorted(response.json()["plants"], key=lambda x: x["id"])
    expected_sorted = sorted(
        [
            {"id": str(plant.id), "name": plant.name}
            for plant in setup_role_setting_create["plants"]
        ],
        key=lambda x: x["id"],
    )
    assert actual_sorted == expected_sorted

    actual_sorted = sorted(response.json()["scadas"], key=lambda x: x["id"])
    expected_sorted = sorted(
        [
            {"id": str(scada.id), "name": scada.name}
            for scada in setup_role_setting_create["scadas"]
        ],
        key=lambda x: x["id"],
    )
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_assignable_plants(
    role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
):
    response = await role_setting_client.get("/role_setting/plants")
    assert response.status_code == 200

    actual_sorted = sorted(response.json(), key=lambda x: x["id"])
    expected_sorted = sorted(
        {
            plant.id: {"id": str(plant.id), "name": plant.name}
            for role in setup_role_setting["roles"]
            for plant in role["plants"]
        }.values(),
        key=lambda x: x["id"],
    )
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_assignable_permissions(
    role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
):
    response = await role_setting_client.get("/role_setting/permissions")
    assert response.status_code == 200

    actual_sorted = sorted(response.json(), key=lambda x: x["operation_en"])
    expected_sorted = sorted(
        {
            f"{permission.module_item_en_name}:{permission.operation_en_name}": {
                "operation_en": permission.operation_en_name,
                "operation_zh": permission.operation_zh_name,
                "item_en_name": permission.module_item_en_name,
                "item_zh_name": permission.module_item_zh_name,
                "module_en_name": permission.module_en_name,
                "module_zh_name": permission.module_zh_name,
            }
            for role in setup_role_setting["roles"]
            for permission in role["permissions"]
        }.values(),
        key=lambda x: x["operation_en"],
    )
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_assignable_scadas(
    role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
):
    response = await role_setting_client.get("/role_setting/scadas")
    assert response.status_code == 200

    actual_sorted = sorted(response.json(), key=lambda x: x["id"])
    expected_sorted = sorted(
        {
            scada.id: {"id": str(scada.id), "name": scada.name}
            for role in setup_role_setting["roles"]
            for scada in role["scadas"]
        }.values(),
        key=lambda x: x["id"],
    )
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_create_role_with_duplicate_name(
    role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
):
    response = await role_setting_client.post(
        "/role_setting/roles",
        json={
            "name": "role1",
            "active": True,
            "permissions": [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting["roles"][0]["permissions"]
            ],
            "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]],
            "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_role_with_invalid_permission(
    role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
):
    response = await role_setting_client.post(
        "/role_setting/roles",
        json={
            "name": "role2",
            "active": True,
            "permissions": ["invalid_permission"],
            "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]],
            "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_role_with_invalid_plant_id(
    role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
):
    response = await role_setting_client.post(
        "/role_setting/roles",
        json={
            "name": "role2",
            "active": True,
            "permissions": [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting["roles"][0]["permissions"]
            ],
            "plant_ids": [str(GenericUUID.next_id())],
            "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_role_with_invalid_scada_id(
    role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
):
    response = await role_setting_client.post(
        "/role_setting/roles",
        json={
            "name": "role2",
            "active": True,
            "permissions": [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting["roles"][0]["permissions"]
            ],
            "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]],
            "scada_ids": [str(GenericUUID.next_id())],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_role(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    role_setting_client: AsyncClient,
    setup_role_setting: dict[str, Any],
):
    response = await role_setting_client.post(
        "/role_setting/roles",
        json={
            "name": "role2",
            "active": True,
            "permissions": [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting["roles"][0]["permissions"]
            ],
            "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]],
            "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]],
        },
    )
    assert response.status_code == 201

    async for app in create_app(setup_role_setting["account"]):
        created_roles = await app.execute(GetCreatedRolesQuery())
        role = next((role for role in created_roles if role.name == "role2"))
        assert role.active is True
        assert set(
            [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in role.permissions
            ]
        ) == set(
            [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting["roles"][0]["permissions"]
            ]
        )
        assert set([str(plant.id) for plant in role.plants]) == set(
            [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]]
        )
        assert set([str(scada.id) for scada in role.scadas]) == set(
            [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]]
        )


@pytest.mark.asyncio
async def test_update_role_with_duplicate_name(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    role_setting_client: AsyncClient,
    setup_role_setting: dict[str, Any],
    setup_role_setting_create: dict[str, Any],
):
    async for app in create_app(setup_role_setting["account"]):
        command = CreateRoleCommand(
            name="role3",
            active=True,
            permissions=[
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting_create["permissions"]
            ],
            plant_ids=[plant.id for plant in setup_role_setting_create["plants"]],
            scada_ids=[scada.id for scada in setup_role_setting_create["scadas"]],
        )
        await app.execute(command)

    response = await role_setting_client.patch(
        f"/role_setting/roles/{setup_role_setting_create['id']}",
        json={
            "name": "role3",
            "active": True,
            "permissions": [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting_create["permissions"]
            ],
            "plant_ids": [str(plant.id) for plant in setup_role_setting_create["plants"]],
            "scada_ids": [str(scada.id) for scada in setup_role_setting_create["scadas"]],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_role_with_invalid_permission(
    role_setting_client: AsyncClient,
    setup_role_setting: dict[str, Any],
    setup_role_setting_create: dict[str, Any],
):
    response = await role_setting_client.patch(
        f"/role_setting/roles/{setup_role_setting_create['id']}",
        json={
            "name": setup_role_setting_create["name"],
            "active": True,
            "permissions": ["invalid_permission"],
            "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][1]["plants"]],
            "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][1]["scadas"]],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_role_with_invalid_plant_id(
    role_setting_client: AsyncClient,
    setup_role_setting_create: dict[str, Any],
):
    response = await role_setting_client.patch(
        f"/role_setting/roles/{setup_role_setting_create['id']}",
        json={
            "name": setup_role_setting_create["name"],
            "active": True,
            "permissions": [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting_create["permissions"]
            ],
            "plant_ids": [str(GenericUUID.next_id())],
            "scada_ids": [str(scada.id) for scada in setup_role_setting_create["scadas"]],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_role_with_invalid_scada_id(
    role_setting_client: AsyncClient,
    setup_role_setting_create: dict[str, Any],
):
    response = await role_setting_client.patch(
        f"/role_setting/roles/{setup_role_setting_create['id']}",
        json={
            "name": setup_role_setting_create["name"],
            "active": True,
            "permissions": [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting_create["permissions"]
            ],
            "plant_ids": [str(plant.id) for plant in setup_role_setting_create["plants"]],
            "scada_ids": [str(GenericUUID.next_id())],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_role(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    role_setting_client: AsyncClient,
    setup_role_setting: dict[str, Any],
    setup_role_setting_create: dict[str, Any],
):
    response = await role_setting_client.patch(
        f"/role_setting/roles/{setup_role_setting_create['id']}",
        json={
            "name": setup_role_setting_create["name"],
            "active": True,
            "permissions": [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting_create["permissions"]
            ],
            "plant_ids": [str(plant.id) for plant in setup_role_setting_create["plants"]],
            "scada_ids": [str(scada.id) for scada in setup_role_setting_create["scadas"]],
        },
    )
    assert response.status_code == 204

    async for app in create_app(setup_role_setting["account"]):
        updated_role = await app.execute(GetRoleQuery(setup_role_setting_create["id"]))
        assert updated_role.name == setup_role_setting_create["name"]
        assert updated_role.active is True
        assert set(
            [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in updated_role.permissions
            ]
        ) == set(
            [
                f"{permission.module_item_en_name}:{permission.operation_en_name}"
                for permission in setup_role_setting_create["permissions"]
            ]
        )
        assert set([str(plant.id) for plant in updated_role.plants]) == set(
            [str(plant.id) for plant in setup_role_setting_create["plants"]]
        )
        assert set([str(scada.id) for scada in updated_role.scadas]) == set(
            [str(scada.id) for scada in setup_role_setting_create["scadas"]]
        )


@pytest.mark.asyncio
async def test_delete_role(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    role_setting_client: AsyncClient,
    setup_role_setting: dict[str, Any],
    setup_role_setting_create: dict[str, Any],
):
    response = await role_setting_client.delete(
        f"/role_setting/roles/{setup_role_setting_create['id']}"
    )
    assert response.status_code == 204

    async for app in create_app(setup_role_setting["account"]):
        with pytest.raises(BusinessRuleValidationException):
            _ = await app.execute(GetRoleQuery(setup_role_setting_create["id"]))
