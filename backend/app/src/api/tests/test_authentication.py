import re
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import Any, AsyncContextManager, ContextManager

import pyotp
import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider, FakeEmailProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.authentication.infrastructure.providers import JwtTokenProvider
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.modules.iot_infra.application.commands import CreatePlantCommand
from src.modules.iot_infra.application.dtos import PlantDto
from src.modules.iot_infra.application.queries import GetPlantsQuery
from src.seedwork.domain.registries import PermissionRegistry
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_authentication(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
) -> PlantDto:
    async with create_transaction_context("root") as ctx:
        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city()
        )
        await ctx.execute_command(create_plant_command)
        plants = await ctx.execute_query(GetPlantsQuery())
        plant = next((plant for plant in plants if plant.name == create_plant_command.name))
        return plant


@pytest.fixture(scope="module")
async def setup_role_for_authentication(
    setup_plant_for_authentication: PlantDto,
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=["custom_overview:view_page"],
            plant_ids=[setup_plant_for_authentication.id],
        )
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        role = next((role for role in created_roles if role.name == create_role_command.name))
        return role


@pytest.fixture(scope="module")
async def setup_user_for_authentication(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    fake_cache_provider: FakeCacheProvider,
    setup_plant_for_authentication: PlantDto,
    setup_role_for_authentication: RoleDto,
) -> Callable[[bool], AsyncContextManager[TransactionContext]]:
    @asynccontextmanager
    async def _make_transaction_context(
        verify_email: bool = True,
    ) -> AsyncGenerator[TransactionContext, None]:
        account = faker.user_name()
        name = faker.user_name()
        email = faker.email()
        two_factor_secret = pyotp.random_base32()
        async with create_transaction_context("root") as ctx:
            command = CreateUserCommand(
                account=account,
                name=name,
                email=email,
                password="a1234567",
                two_factor=two_factor_secret,
                role_ids=[setup_role_for_authentication.id],
            )
            await ctx.execute_command(command)

        async with create_transaction_context(account) as ctx:
            if verify_email:
                assert (
                    email_verification_code := fake_cache_provider.get(
                        "email_verification:" + email
                    )
                ) is not None
                await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))
            ctx.metadata = {
                "account": account,
                "name": name,
                "email": email,
                "password": "a1234567",
                "two_factor_secret": two_factor_secret,
                "permission": "custom_overview:view_page",
                "plant": setup_plant_for_authentication,
            }
            yield ctx

    return _make_transaction_context


@pytest.mark.integration
async def test_verify_email_with_wrong_code(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(False) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post("/authentication/verify_email", json={"code": "error!"})
    assert response.status_code == 400


@pytest.mark.integration
async def test_verify_email_with_correct_code(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
    fake_email_provider: FakeEmailProvider,
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(False) as user:
        metadata = user.metadata

    email_verification_code: str = fake_email_provider.sent_emails[metadata["email"]]["message"]
    match = re.search(r"\d+", email_verification_code)
    assert match is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post(
            "/authentication/verify_email",
            json={"code": match.group(), "ip": "127.0.0.1"},
        )
    assert response.status_code == 204


@pytest.mark.integration
async def test_login_with_wrong_account(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(False) as user:
        metadata = user.metadata

    with create_api_client("") as api_client:
        response = await api_client.post(
            "/authentication/login",
            data={
                "username": "wrong_account",
                "password": metadata["password"],
            },
        )
    assert response.status_code == 401


@pytest.mark.integration
async def test_login_with_wrong_password(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(False) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post(
            "/authentication/login",
            data={
                "username": metadata["account"],
                "password": "wrong_password",
            },
        )
    assert response.status_code == 401


@pytest.mark.integration
async def test_login_with_access_token(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(False) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post(
            "/authentication/login",
            data={
                "username": metadata["account"],
                "password": metadata["password"],
            },
        )
    assert response.status_code == 200
    assert response.json()["account"] == metadata["account"]
    assert response.json()["name"] == metadata["name"]
    assert response.json()["access_token"] == JwtTokenProvider().create_access_token(
        subject=metadata["account"]
    )


@pytest.mark.integration
async def test_get_two_factor_qrcode(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(True) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.get("/authentication/two_factor_qrcode")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert len(response.content) > 0


@pytest.mark.integration
async def test_verify_two_factor_with_wrong_code(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(True) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post(
            "/authentication/verify_two_factor", json={"code": "error!", "ip": "127.0.0.1"}
        )
    assert response.status_code == 400


@pytest.mark.integration
async def test_verify_two_factor_with_correct_code(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(True) as user:
        metadata = user.metadata

    totp = pyotp.TOTP(metadata["two_factor_secret"])
    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post(
            "/authentication/verify_two_factor",
            json={"code": totp.now(), "ip": "127.0.0.1"},
        )
    assert response.status_code == 204


@pytest.mark.integration
async def test_forgot_two_factor(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
    fake_email_provider: FakeEmailProvider,
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(True) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post("/authentication/forgot_two_factor")
    assert response.status_code == 204
    assert metadata["email"] in fake_email_provider.sent_emails


@pytest.mark.integration
async def test_update_password_with_wrong_old_password(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(True) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.patch(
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
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(True) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.patch(
            "/authentication/update_password",
            json={
                "old_password": metadata["password"],
                "new_password": "a12345678",
                "confirm_password": "a12345678",
            },
        )
    assert response.status_code == 204


@pytest.mark.integration
async def test_get_plants(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(True) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.get("/authentication/plants")
    assert response.status_code == 200
    assert response.json()[0] == {"id": str(metadata["plant"].id), "name": metadata["plant"].name}


@pytest.mark.integration
async def test_get_permissions(
    setup_user_for_authentication: Callable[[bool], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_authentication(True) as user:
        metadata = user.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.get("/authentication/permissions")
    assert response.status_code == 200
    assert (permission := PermissionRegistry.get_by_permission(metadata["permission"])) is not None
    assert response.json()[0] == {
        "operation_en": permission.en_name,
        "operation_zh": permission.zh_name,
        "item_en_name": permission.module_item.en_name,
        "item_zh_name": permission.module_item.zh_name,
        "module_en_name": permission.module_item.module.en_name,
        "module_zh_name": permission.module_item.module.zh_name,
    }
