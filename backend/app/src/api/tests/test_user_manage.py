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
from src.modules.identity.application.dtos import UserDto
from src.modules.identity.domain.value_objects import AlarmLevel


@pytest.fixture(scope="module")
async def setup_user_manage(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    fake_cache_provider: FakeCacheProvider,
) -> AsyncGenerator[dict[str, Any], None]:
    user1: UserDto | None = None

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
        created_users = await app.execute(GetDescendantsQuery())
        user1 = next((user for user in created_users if user.account == "user1"))

    async for app in create_app("user1"):
        email_verification_code = fake_cache_provider.get("email_verification:user1@example.com")
        assert email_verification_code is not None
        command = VerifyEmailCommand(code=email_verification_code)
        await app.execute(command)

    assert user1 is not None
    yield {"id": user1.id, "account": user1.account, "email": user1.email}


@pytest.fixture(scope="module")
async def setup_user_manage_create(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    setup_user_manage: dict[str, Any],
) -> AsyncGenerator[dict[str, Any], None]:
    user2: UserDto | None = None

    async for app in create_app(setup_user_manage["account"]):
        plants = await app.execute(GetPlantsQuery())
        command = CreateRoleCommand(name="role2", plant_ids=[plants[0].id])
        await app.execute(command)
        created_roles = await app.execute(GetCreatedRolesQuery())
        command = CreateUserCommand(
            account="user2",
            name="user2",
            email="user2@example.com",
            password="a1234567",
            role_ids=[role.id for role in created_roles],
        )
        await app.execute(command)
        created_users = await app.execute(GetDescendantsQuery())
        user2 = next((user for user in created_users if user.account == "user2"))

    assert user2 is not None
    yield {
        "id": user2.id,
        "account": user2.account,
        "name": user2.name,
        "email": user2.email,
        "plants": user2.plants,
        "roles": user2.roles,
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
    assert response.json()["items"][0]["id"] == str(setup_user_manage_create["id"])
    assert response.json()["items"][0]["account"] == setup_user_manage_create["account"]
    assert response.json()["items"][0]["name"] == setup_user_manage_create["name"]

    actual_sorted = sorted(response.json()["items"][0]["plants"], key=lambda x: x["id"])
    expected_sorted = sorted(
        [{"id": str(plant.id), "name": plant.name} for plant in setup_user_manage_create["plants"]],
        key=lambda x: x["id"],
    )
    assert actual_sorted == expected_sorted

    actual_sorted = sorted(response.json()["items"][0]["roles"], key=lambda x: x["id"])
    expected_sorted = sorted(
        [{"id": str(role.id), "name": role.name} for role in setup_user_manage_create["roles"]],
        key=lambda x: x["id"],
    )
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_user_out_of_descendants(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get(f"/user_manage/users/{GenericUUID.next_id()}")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_get_user_by_id(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get(f"/user_manage/users/{setup_user_manage_create['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == str(setup_user_manage_create["id"])
    assert response.json()["account"] == setup_user_manage_create["account"]
    assert response.json()["name"] == setup_user_manage_create["name"]
    assert response.json()["email"] == setup_user_manage_create["email"]

    actual_sorted = sorted(response.json()["plants"], key=lambda x: x["id"])
    expected_sorted = sorted(
        [{"id": str(plant.id), "name": plant.name} for plant in setup_user_manage_create["plants"]],
        key=lambda x: x["id"],
    )
    assert actual_sorted == expected_sorted

    actual_sorted = sorted(response.json()["roles"], key=lambda x: x["id"])
    expected_sorted = sorted(
        [{"id": str(role.id), "name": role.name} for role in setup_user_manage_create["roles"]],
        key=lambda x: x["id"],
    )
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_created_roles(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get("/user_manage/created_roles")
    assert response.status_code == 200
    assert response.json()[0]["id"] == str(setup_user_manage_create["roles"][0].id)
    assert response.json()[0]["name"] == setup_user_manage_create["roles"][0].name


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
            "role_ids": [str(setup_user_manage_create["roles"][0].id)],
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
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    user_manage_client: AsyncClient,
    fake_email_provider: FakeEmailProvider,
    setup_user_manage: dict[str, Any],
    setup_user_manage_create: dict[str, Any],
):
    response = await user_manage_client.post(
        "/user_manage/users",
        json={
            "account": "user3",
            "name": "user3",
            "email": "user3@example.com",
            "password": "a1234567",
            "role_ids": [str(setup_user_manage_create["roles"][0].id)],
        },
    )
    assert response.status_code == 201

    assert "user3@example.com" in fake_email_provider.sent_emails

    async for app in create_app(setup_user_manage["account"]):
        descendants = await app.execute(GetDescendantsQuery())
        user = next((user for user in descendants if user.account == "user3"))
        assert user.name == "user3"
        assert user.email == "user3@example.com"
        assert set([str(role.id) for role in user.roles]) == set(
            [str(setup_user_manage_create["roles"][0].id)]
        )


@pytest.mark.asyncio
async def test_get_assignable_roles(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get(
        f"/user_manage/users/{setup_user_manage_create['id']}/assignable_roles"
    )
    assert response.status_code == 200
    assert response.json()[0]["id"] == str(setup_user_manage_create["roles"][0].id)
    assert response.json()[0]["name"] == setup_user_manage_create["roles"][0].name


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
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    user_manage_client: AsyncClient,
    fake_notify_provider: FakeNotifyProvider,
    setup_user_manage: dict[str, Any],
    setup_user_manage_create: dict[str, Any],
):
    response = await user_manage_client.patch(
        f"/user_manage/users/{setup_user_manage_create['id']}",
        json={
            "name": "user3_updated",
            "email": "user3_updated@example.com",
            "alarm_level": AlarmLevel.MEDIUM,
            "role_ids": [str(setup_user_manage_create["roles"][0].id)],
        },
    )
    assert response.status_code == 204

    assert setup_user_manage_create["account"] in fake_notify_provider.sent_messages

    async for app in create_app(setup_user_manage["account"]):
        descendants = await app.execute(GetDescendantsQuery())
        user = next(
            (user for user in descendants if user.account == setup_user_manage_create["account"])
        )
        assert user.name == "user3_updated"
        assert user.email == "user3_updated@example.com"
        assert set([str(role.id) for role in user.roles]) == set(
            [str(setup_user_manage_create["roles"][0].id)]
        )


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


@pytest.mark.asyncio
async def test_delete_manager(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    root_api_client: AsyncClient,
):
    root_user_id: GenericUUID | None = None

    async for app in create_app("root"):
        root_user_id = app.active_request.state.current_user_id

    assert root_user_id is not None

    response = await root_api_client.delete(f"/user_manage/users/{root_user_id}")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_delete_user(root_api_client: AsyncClient, setup_user_manage: dict[str, Any]):
    response = await root_api_client.delete(f"/user_manage/users/{setup_user_manage['id']}")
    assert response.status_code == 204

    response = await root_api_client.get(f"/user_manage/users/{setup_user_manage['id']}")
    assert response.status_code == 400
