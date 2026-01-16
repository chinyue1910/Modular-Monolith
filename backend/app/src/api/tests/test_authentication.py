import pytest
from typing import Any
from fastapi.testclient import TestClient
from src.config import redis_settings
from src.modules.identity.application.commands import CreateUserCommand
from src.modules.shared.infrastructure.providers import RedisCacheProvider
from src.seedwork.infrastructure import Application
from collections.abc import AsyncGenerator

redis_cache_provider = RedisCacheProvider(
    host=redis_settings.REDIS_ADDRESS,
    port=redis_settings.REDIS_PORT,
    db=redis_settings.REDIS_DB,
)


@pytest.fixture(scope="module")
async def setup_authentication(
    root_app: Application,
) -> AsyncGenerator[dict[str, Any], None]:
    command = CreateUserCommand(
        account="test", name="test", email="test@test.com", password="a1234567"
    )
    await root_app.execute_command(command)

    code = redis_cache_provider.get("email_verification:test@test.com")

    yield {
        "account": "test",
        "name": "test",
        "email": "test@test.com",
        "password": "a1234567",
        "code": code,
    }


@pytest.mark.asyncio
async def test_verify_email(setup_authentication: dict[str, Any], api_client: TestClient):
    response = api_client.post(
        "/authentication/verify_email", data={"code": setup_authentication["code"]}
    )
    assert response.status_code == 204
