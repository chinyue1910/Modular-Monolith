from collections.abc import AsyncGenerator, Callable
from typing import Any

import pytest
from httpx import AsyncClient
from src.conftest import FakeCacheProvider, FakeEmailProvider, FakeNotifyProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.queries import GetCreatedRolesQuery, GetDescendantsQuery
from src.modules.iot_infra.application.queries import GetPlantsQuery
from src.seedwork.infrastructure import Application
from src.seedwork.domain.value_objects import GenericUUID
from src.modules.identity.domain.value_objects import AlarmLevel


@pytest.fixture(scope="module")
async def setup_user_manage(root_app: Application) -> AsyncGenerator[dict[str, Any], None]:
    roles = await root_app.execute(GetCreatedRolesQuery())
    command = CreateUserCommand(
        account="user1",
        name="user1",
        email="user1@example.com",
        password="a1234567",
        role_ids=[role.id for role in roles],
    )
    await root_app.execute(command)

    yield {"account": "user1", "email": "user1@example.com"}


@pytest.fixture(scope="module")
async def user_manage_app(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    fake_cache_provider: FakeCacheProvider,
    setup_user_manage: dict[str, Any],
) -> AsyncGenerator[Application, None]:
    async for app in create_app(setup_user_manage["account"]):
        email_verification_code = fake_cache_provider.get(
            f"email_verification:{setup_user_manage['email']}"
        )
        assert email_verification_code is not None
        command = VerifyEmailCommand(code=email_verification_code)
        await app.execute(command)
        yield app


@pytest.fixture(scope="module")
async def setup_user_manage_create(
    user_manage_app: Application, setup_user_manage: dict[str, Any]
) -> AsyncGenerator[dict[str, Any], None]:
    plants = await user_manage_app.execute(GetPlantsQuery())
    command = CreateRoleCommand(name="role2", plant_ids=[plants[0].id])
    await user_manage_app.execute(command)
    created_roles = await user_manage_app.execute(GetCreatedRolesQuery())
    print(created_roles)
    command = CreateUserCommand(
        account="user2",
        name="user2",
        email="user2@example.com",
        password="a1234567",
        role_ids=[role.id for role in created_roles],
    )
    await user_manage_app.execute(command)
    created_users = await user_manage_app.execute(GetDescendantsQuery())
    user2 = next((user for user in created_users if user.account == "user2"), None)
    assert user2 is not None

    yield {
        "id": str(user2.id),
        "account": "user2",
        "name": "user2",
        "email": "user2@example.com",
        "plants": [{"id": str(plants.id), "name": plants.name} for plants in user2.plants],
        "roles": [{"id": str(role.id), "name": role.name} for role in user2.roles],
    }


@pytest.fixture(scope="module")
async def user_manage_client(
    create_api_client: Callable[[str], AsyncClient], setup_user_manage: dict[str, Any]
) -> AsyncGenerator[AsyncClient, None]:
    async with create_api_client(setup_user_manage["account"]) as client:
        yield client


@pytest.mark.asyncio
async def test_get_all_users(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get("/user_manage/users")
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == setup_user_manage_create["id"]
    assert response.json()["items"][0]["account"] == setup_user_manage_create["account"]
    assert response.json()["items"][0]["name"] == setup_user_manage_create["name"]

    actual_sorted = sorted(response.json()["items"][0]["plants"], key=lambda x: x["id"])
    expected_sorted = sorted(setup_user_manage_create["plants"], key=lambda x: x["id"])
    assert actual_sorted == expected_sorted

    actual_sorted = sorted(response.json()["items"][0]["roles"], key=lambda x: x["id"])
    expected_sorted = sorted(setup_user_manage_create["roles"], key=lambda x: x["id"])
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_user_out_of_descendants(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get(f"/user_manage/users/{str(GenericUUID.next_id())}")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_get_user_by_id(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get(f"/user_manage/users/{setup_user_manage_create['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == setup_user_manage_create["id"]
    assert response.json()["account"] == setup_user_manage_create["account"]
    assert response.json()["name"] == setup_user_manage_create["name"]
    assert response.json()["email"] == setup_user_manage_create["email"]

    actual_sorted = sorted(response.json()["plants"], key=lambda x: x["id"])
    expected_sorted = sorted(setup_user_manage_create["plants"], key=lambda x: x["id"])
    assert actual_sorted == expected_sorted

    actual_sorted = sorted(response.json()["roles"], key=lambda x: x["id"])
    expected_sorted = sorted(setup_user_manage_create["roles"], key=lambda x: x["id"])
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_created_roles(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get("/user_manage/created_roles")
    assert response.status_code == 200
    assert response.json()[0]["id"] == setup_user_manage_create["roles"][0]["id"]
    assert response.json()[0]["name"] == setup_user_manage_create["roles"][0]["name"]


@pytest.mark.asyncio
async def test_create_user_with_duplicate_account(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.post(
        "/user_manage/users",
        json={
            "account": "user2",
            "name": "user2",
            "email": "user2@example.com",
            "password": "a1234567",
            "role_ids": [setup_user_manage_create["roles"][0]["id"]],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_user_with_invalid_role_ids(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.post(
        "/user_manage/users",
        json={
            "account": "user3",
            "name": "user3",
            "email": "user3@example.com",
            "password": "a1234567",
            "role_ids": [str(GenericUUID.next_id())],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_user(
    user_manage_client: AsyncClient,
    fake_email_provider: FakeEmailProvider,
    setup_user_manage_create: dict[str, Any],
):
    response = await user_manage_client.post(
        "/user_manage/users",
        json={
            "account": "user3",
            "name": "user3",
            "email": "user3@example.com",
            "password": "a1234567",
            "role_ids": [setup_user_manage_create["roles"][0]["id"]],
        },
    )
    assert response.status_code == 201

    assert "user3@example.com" in fake_email_provider.sent_emails


@pytest.mark.asyncio
async def test_get_assignable_roles(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get(
        f"/user_manage/users/{setup_user_manage_create['id']}/assignable_roles"
    )
    assert response.status_code == 200
    assert response.json()[0]["id"] == setup_user_manage_create["roles"][0]["id"]
    assert response.json()[0]["name"] == setup_user_manage_create["roles"][0]["name"]


@pytest.mark.asyncio
async def test_update_user_with_invalid_role_ids(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.patch(
        f"/user_manage/users/{setup_user_manage_create['id']}",
        json={
            "name": "user3_updated",
            "email": "user3_updated@example.com",
            "alarm_level": AlarmLevel.MEDIUM,
            "role_ids": [str(GenericUUID.next_id())],
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_user(
    user_manage_client: AsyncClient,
    fake_notify_provider: FakeNotifyProvider,
    setup_user_manage_create: dict[str, Any],
):
    response = await user_manage_client.patch(
        f"/user_manage/users/{setup_user_manage_create['id']}",
        json={
            "name": "user3_updated",
            "email": "user3_updated@example.com",
            "alarm_level": AlarmLevel.MEDIUM,
            "role_ids": [setup_user_manage_create["roles"][0]["id"]],
        },
    )
    assert response.status_code == 204

    response = await user_manage_client.get(f"/user_manage/users/{setup_user_manage_create['id']}")
    assert response.json()["id"] == setup_user_manage_create["id"]
    assert response.json()["name"] == "user3_updated"
    assert response.json()["email"] == "user3_updated@example.com"

    assert setup_user_manage_create["account"] in fake_notify_provider.sent_messages


@pytest.mark.asyncio
async def test_reset_password(
    user_manage_client: AsyncClient,
    setup_user_manage_create: dict[str, Any],
    create_api_client: Callable[[str], AsyncClient],
):
    response = await user_manage_client.patch(
        f"/user_manage/reset_password/{setup_user_manage_create['id']}",
        json={"password": "a123456789"},
    )
    assert response.status_code == 204

    async with create_api_client("") as client:
        response = await client.post(
            "/authentication/login",
            data={"username": setup_user_manage_create["account"], "password": "a123456789"},
        )
        assert response.status_code == 200
