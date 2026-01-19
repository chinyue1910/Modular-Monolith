from collections.abc import AsyncGenerator
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from src.config import redis_settings
from src.modules.authentication.infrastructure.providers import JwtTokenProvider
from src.modules.identity.application.commands import CreateUserCommand
from src.modules.shared.infrastructure.providers import RedisCacheProvider
from src.seedwork.infrastructure import Application

redis_cache_provider = RedisCacheProvider(
    host=redis_settings.REDIS_ADDRESS,
    port=redis_settings.REDIS_PORT,
    db=redis_settings.REDIS_DB,
)


@pytest.fixture(scope="module")
async def setup_authentication(app: Application) -> AsyncGenerator[dict[str, Any], None]:
    command = CreateUserCommand(
        account="test", name="test", email="test@test.com", password="a1234567"
    )
    await app.execute(command)

    code = redis_cache_provider.get("email_verification:test@test.com")

    yield {
        "account": "test",
        "name": "test",
        "email": "test@test.com",
        "password": "a1234567",
        "code": code,
    }


@pytest.fixture(scope="module")
async def authentication_api_client(
    api: FastAPI, setup_authentication: dict[str, Any]
) -> AsyncGenerator[AsyncClient, None]:
    token_provider = JwtTokenProvider()
    access_token = token_provider.create_access_token(subject=setup_authentication["account"])
    async with AsyncClient(
        transport=ASGITransport(app=api),
        base_url="http://test",
        headers={"Authorization": f"bearer {access_token}"},
    ) as async_client:
        yield async_client


@pytest.mark.integration
async def test_login_with_wrong_account(
    api_client: AsyncClient, setup_authentication: dict[str, Any]
):
    response = await api_client.post(
        "/authentication/login",
        data={
            "username": "wrong_account",
            "password": setup_authentication["password"],
        },
    )
    assert response.status_code == 401


@pytest.mark.integration
async def test_login_with_wrong_password(
    api_client: AsyncClient, setup_authentication: dict[str, Any]
):
    response = await api_client.post(
        "/authentication/login",
        data={
            "username": setup_authentication["account"],
            "password": "wrong_password",
        },
    )
    assert response.status_code == 401


@pytest.mark.integration
async def test_login_with_access_token(
    api_client: AsyncClient, setup_authentication: dict[str, Any]
):
    response = await api_client.post(
        "/authentication/login",
        data={
            "username": setup_authentication["account"],
            "password": setup_authentication["password"],
        },
    )
    assert response.status_code == 200
    assert response.json()["account"] == setup_authentication["account"]
    assert response.json()["name"] == setup_authentication["name"]
    assert response.json()["access_token"] == JwtTokenProvider().create_access_token(
        subject=setup_authentication["account"]
    )


@pytest.mark.integration
async def test_verify_email_with_wrong_code(
    authentication_api_client: AsyncClient, setup_authentication: dict[str, Any]
):
    response = await authentication_api_client.post(
        "/authentication/verify_email", json={"code": "666666"}
    )
    assert response.status_code == 400


@pytest.mark.integration
async def test_verify_email_with_correct_code(
    authentication_api_client: AsyncClient, setup_authentication: dict[str, Any]
):
    print(setup_authentication)
    response = await authentication_api_client.post(
        "/authentication/verify_email", json={"code": setup_authentication["code"]}
    )
    assert response.status_code == 204
