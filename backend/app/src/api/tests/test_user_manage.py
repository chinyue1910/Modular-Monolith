from collections.abc import AsyncGenerator, Callable
from typing import Any

import pytest
from httpx import AsyncClient
from src.conftest import FakeCacheProvider
from src.modules.identity.application.commands import CreateUserCommand
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.seedwork.infrastructure import Application


@pytest.fixture(scope="module")
async def setup_user_manage(root_app: Application) -> AsyncGenerator[dict[str, Any], None]:
    roles = await root_app.execute(GetCreatedRolesQuery())
    command = CreateUserCommand(
        account="test",
        name="test",
        email="test@example.com",
        password="a1234567",
        role_ids=[role.id for role in roles],
    )
    await root_app.execute(command)

    yield {"account": "test", "email": "test@example.com"}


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
    user_manage_app: Application,
) -> AsyncGenerator[dict[str, Any], None]:
    roles = await user_manage_app.execute(GetCreatedRolesQuery())
    command = CreateUserCommand(
        account="test1",
        name="test1",
        email="test1@example.com",
        password="a1234567",
        role_ids=[role.id for role in roles],
    )
    await user_manage_app.execute(command)

    yield {
        "account": "test1",
        "name": "test1",
        "email": "test1@example.com",
        "plants": [{"id": str(plant.id), "name": plant.name} for plant in roles],
        "roles": [{"id": str(role.id), "name": role.name} for role in roles],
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
    assert response.json()["items"][0]["account"] == setup_user_manage_create["account"]
    assert response.json()["items"][0]["name"] == setup_user_manage_create["name"]

    actual_sorted = sorted(response.json()["items"][0]["plants"], key=lambda x: x["id"])
    expected_sorted = sorted(setup_user_manage_create["plants"], key=lambda x: x["id"])
    assert actual_sorted == expected_sorted

    actual_sorted = sorted(response.json()["items"][0]["roles"], key=lambda x: x["id"])
    expected_sorted = sorted(setup_user_manage_create["roles"], key=lambda x: x["id"])
    assert actual_sorted == expected_sorted


@pytest.mark.asyncio
async def test_get_user_by_id(
    user_manage_client: AsyncClient, setup_user_manage_create: dict[str, Any]
):
    response = await user_manage_client.get("/user_manage/users")
    user_id = response.json()["items"][0]["id"]

    response = await user_manage_client.get(f"/user_manage/users/{user_id}")
    assert response.status_code == 200
    assert response.json()["id"] == user_id
    assert response.json()["account"] == setup_user_manage_create["account"]
    assert response.json()["name"] == setup_user_manage_create["name"]
    assert response.json()["email"] == setup_user_manage_create["email"]

    actual_sorted = sorted(response.json()["plants"], key=lambda x: x["id"])
    expected_sorted = sorted(setup_user_manage_create["plants"], key=lambda x: x["id"])
    assert actual_sorted == expected_sorted

    actual_sorted = sorted(response.json()["roles"], key=lambda x: x["id"])
    expected_sorted = sorted(setup_user_manage_create["roles"], key=lambda x: x["id"])
    assert actual_sorted == expected_sorted
