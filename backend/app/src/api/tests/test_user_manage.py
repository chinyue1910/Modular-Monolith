import re
from collections.abc import AsyncGenerator, Callable
from typing import Any, cast

import pyotp
import pytest
import random
from httpx import AsyncClient
from src.conftest import FakeEmailProvider
from src.modules.identity.application.commands import CreateUserCommand
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.modules.notification.application.providers import EmailProvider
from src.seedwork.infrastructure import Application
from src.modules.authentication.infrastructure.providers import JwtTokenProvider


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

    yield {"account": "test"}


@pytest.fixture(scope="module")
async def user_manage_app(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
    setup_user_manage: dict[str, Any],
) -> AsyncGenerator[Application, None]:
    async for app in create_app(setup_user_manage["account"]):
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

    yield {"account": "test1"}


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
    response = await user_manage_client.get("/users")
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["account"] == "test1"
