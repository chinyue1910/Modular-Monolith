import random
import re
from collections.abc import AsyncGenerator, Callable
from typing import Any

import pyotp
import pytest
from httpx import AsyncClient
from src.conftest import FakeEmailProvider
from src.modules.authentication.infrastructure.providers import JwtTokenProvider
from src.modules.identity.application.commands import CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.seedwork.infrastructure import Application


@pytest.fixture(scope="module")
async def setup_authentication(
    create_app: Callable[[str], AsyncGenerator[Application, None]],
) -> AsyncGenerator[dict[str, Any], None]:
    two_factor_secret = pyotp.random_base32()
    role: RoleDto | None = None
    async for app in create_app("root"):
        role = random.choice(await app.execute(GetCreatedRolesQuery()))
        command = CreateUserCommand(
            account="user1",
            name="user1",
            email="user1@example.com",
            password="a1234567",
            two_factor=two_factor_secret,
            role_ids=[role.id],
        )
        await app.execute(command)

    assert role is not None
    yield {
        "account": "user1",
        "name": "user1",
        "email": "user1@example.com",
        "password": "a1234567",
        "two_factor_secret": two_factor_secret,
        "plants": [{"id": plant.id, "name": plant.name} for plant in role.plants],
        "permissions": role.permissions,
    }


@pytest.fixture(scope="module")
async def authentication_api_client(
    create_api_client: Callable[[str], AsyncClient], setup_authentication: dict[str, Any]
) -> AsyncGenerator[AsyncClient, None]:
    async with create_api_client(setup_authentication["account"]) as api_client:
        yield api_client


@pytest.mark.integration
async def test_verify_email_with_wrong_code(
    authentication_api_client: AsyncClient, setup_authentication: dict[str, Any]
):
    response = await authentication_api_client.post(
        "/authentication/verify_email", json={"code": "error!"}
    )
    assert response.status_code == 400


@pytest.mark.integration
async def test_verify_email_with_correct_code(
    authentication_api_client: AsyncClient,
    fake_email_provider: FakeEmailProvider,
    setup_authentication: dict[str, Any],
):
    email_verification_code: str = fake_email_provider.sent_emails[setup_authentication["email"]][
        "message"
    ]
    match = re.search(r"\d+", email_verification_code)
    assert match is not None

    response = await authentication_api_client.post(
        "/authentication/verify_email",
        json={"code": match.group(), "ip": "127.0.0.1"},
    )
    assert response.status_code == 204


@pytest.mark.integration
async def test_login_with_wrong_account(
    create_api_client: Callable[[str], AsyncClient], setup_authentication: dict[str, Any]
):
    async with create_api_client("") as api_client:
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
    create_api_client: Callable[[str], AsyncClient], setup_authentication: dict[str, Any]
):
    async with create_api_client("") as api_client:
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
    create_api_client: Callable[[str], AsyncClient], setup_authentication: dict[str, Any]
):
    async with create_api_client("") as api_client:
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
async def test_get_two_factor_qrcode(
    authentication_api_client: AsyncClient, setup_authentication: dict[str, Any]
):
    response = await authentication_api_client.get("/authentication/two_factor_qrcode")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert len(response.content) > 0


@pytest.mark.integration
async def test_verify_two_factor_with_wrong_code(
    authentication_api_client: AsyncClient, setup_authentication: dict[str, Any]
):
    response = await authentication_api_client.post(
        "/authentication/verify_two_factor", json={"code": "error!", "ip": "127.0.0.1"}
    )
    assert response.status_code == 400


@pytest.mark.integration
async def test_verify_two_factor_with_correct_code(
    authentication_api_client: AsyncClient, setup_authentication: dict[str, Any]
):
    totp = pyotp.TOTP(setup_authentication["two_factor_secret"])
    response = await authentication_api_client.post(
        "/authentication/verify_two_factor",
        json={"code": totp.now(), "ip": "127.0.0.1"},
    )
    assert response.status_code == 204


@pytest.mark.integration
async def test_forgot_two_factor(
    authentication_api_client: AsyncClient,
    fake_email_provider: FakeEmailProvider,
    setup_authentication: dict[str, Any],
):
    response = await authentication_api_client.post("/authentication/forgot_two_factor")
    assert response.status_code == 204

    two_factor_code: str = fake_email_provider.sent_emails[setup_authentication["email"]]["message"]
    match = re.search(r"\d+", two_factor_code)
    assert match is not None

    response = await authentication_api_client.post(
        "/authentication/verify_two_factor",
        json={"code": match.group(), "ip": "127.0.0.1"},
    )
    assert response.status_code == 204


@pytest.mark.integration
async def test_update_password_with_wrong_old_password(
    authentication_api_client: AsyncClient,
    setup_authentication: dict[str, Any],
):
    response = await authentication_api_client.patch(
        "/authentication/update_password",
        json={
            "old_password": "error1234567",
            "new_password": "a12345678",
            "confirm_password": "a12345678",
        },
    )
    assert response.status_code == 403


@pytest.mark.integration
async def test_update_password_with_correct_old_password(
    authentication_api_client: AsyncClient,
    setup_authentication: dict[str, Any],
):
    response = await authentication_api_client.patch(
        "/authentication/update_password",
        json={
            "old_password": setup_authentication["password"],
            "new_password": "a12345678",
            "confirm_password": "a12345678",
        },
    )
    assert response.status_code == 204


@pytest.mark.integration
async def test_get_plants(
    authentication_api_client: AsyncClient,
    setup_authentication: dict[str, Any],
):
    response = await authentication_api_client.get("/authentication/plants")
    assert response.status_code == 200
    actual_sorted = sorted(response.json(), key=lambda x: x["id"])
    expected_sorted = sorted(
        [
            {"id": str(plant["id"]), "name": plant["name"]}
            for plant in setup_authentication["plants"]
        ],
        key=lambda x: x["id"],
    )
    print(actual_sorted)
    print(expected_sorted)
    assert actual_sorted == expected_sorted


@pytest.mark.integration
async def test_get_permissions(
    authentication_api_client: AsyncClient,
    setup_authentication: dict[str, Any],
):
    response = await authentication_api_client.get("/authentication/permissions")
    assert response.status_code == 200

    actual_sorted = sorted(response.json(), key=lambda x: x["operation_en"])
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
            for permission in setup_authentication["permissions"]
        ],
        key=lambda x: x["operation_en"],
    )
    assert actual_sorted == expected_sorted
