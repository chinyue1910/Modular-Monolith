import re
from collections.abc import AsyncGenerator, Callable

import pyotp
import pytest
from httpx import AsyncClient
from src.conftest import FakeEmailProvider, FakeCacheProvider
from src.modules.authentication.infrastructure.providers import JwtTokenProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateUserCommand, CreateRoleCommand
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.modules.iot_infra.application.commands import CreatePlantCommand
from src.modules.iot_infra.application.queries import GetPlantsQuery
from src.seedwork.infrastructure import TransactionContext
from src.modules.iot_infra.application.dtos import PlantDto
from src.seedwork.domain.registries import PermissionRegistry


@pytest.mark.integration
async def test_verify_email_with_wrong_code(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
):
    async for ctx in create_transaction_context("root"):
        command = CreateUserCommand(
            account="test_verify_email_with_wrong_code_account",
            name="test_verify_email_with_wrong_code_name",
            email="test_verify_email_with_wrong_code_email@example.com",
            password="a1234567",
        )
        await ctx.execute_command(command)

    async with create_api_client("test_verify_email_with_wrong_code_account") as api_client:
        response = await api_client.post("/authentication/verify_email", json={"code": "error!"})
    assert response.status_code == 400


@pytest.mark.integration
async def test_verify_email_with_correct_code(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
    fake_email_provider: FakeEmailProvider,
):
    async for ctx in create_transaction_context("root"):
        command = CreateUserCommand(
            account="test_verify_email_with_correct_code_account",
            name="test_verify_email_with_correct_code_name",
            email="test_verify_email_with_correct_code_email@example.com",
            password="a1234567",
        )
        await ctx.execute_command(command)

    email_verification_code: str = fake_email_provider.sent_emails[
        "test_verify_email_with_correct_code_email@example.com"
    ]["message"]
    match = re.search(r"\d+", email_verification_code)
    assert match is not None

    async with create_api_client("test_verify_email_with_correct_code_account") as api_client:
        response = await api_client.post(
            "/authentication/verify_email",
            json={"code": match.group(), "ip": "127.0.0.1"},
        )
    assert response.status_code == 204


@pytest.mark.integration
async def test_login_with_wrong_account(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
):
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateUserCommand(
                account="test_login_with_wrong_account_account",
                name="test_login_with_wrong_account_name",
                email="test_login_with_wrong_account_email@example.com",
                password="a1234567",
            )
        )

    async with create_api_client("") as api_client:
        response = await api_client.post(
            "/authentication/login",
            data={
                "username": "wrong_account",
                "password": "a1234567",
            },
        )
    assert response.status_code == 401


@pytest.mark.integration
async def test_login_with_wrong_password(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
):
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateUserCommand(
                account="test_login_with_wrong_password_account",
                name="test_login_with_wrong_password_name",
                email="test_login_with_wrong_password_email@example.com",
                password="a1234567",
            )
        )

    async with create_api_client("") as api_client:
        response = await api_client.post(
            "/authentication/login",
            data={
                "username": "test_login_with_wrong_password_account",
                "password": "wrong_password",
            },
        )
    assert response.status_code == 401


@pytest.mark.integration
async def test_login_with_access_token(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
):
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateUserCommand(
                account="test_login_with_access_token_account",
                name="test_login_with_access_token_name",
                email="test_login_with_access_token_email@example.com",
                password="a1234567",
            )
        )

    async with create_api_client("") as api_client:
        response = await api_client.post(
            "/authentication/login",
            data={
                "username": "test_login_with_access_token_account",
                "password": "a1234567",
            },
        )
    assert response.status_code == 200
    assert response.json()["account"] == "test_login_with_access_token_account"
    assert response.json()["name"] == "test_login_with_access_token_name"
    assert response.json()["access_token"] == JwtTokenProvider().create_access_token(
        subject="test_login_with_access_token_account"
    )


@pytest.mark.integration
async def test_get_two_factor_qrcode(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
    fake_cache_provider: FakeCacheProvider,
):
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateUserCommand(
                account="test_get_two_factor_qrcode_account",
                name="test_get_two_factor_qrcode_name",
                email="test_get_two_factor_qrcode_email@example.com",
                password="a1234567",
            )
        )
    assert (
        email_verification_code := fake_cache_provider.get(
            "email_verification:test_get_two_factor_qrcode_email@example.com"
        )
    ) is not None
    async for ctx in create_transaction_context("test_get_two_factor_qrcode_account"):
        await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))

    async with create_api_client("test_get_two_factor_qrcode_account") as api_client:
        response = await api_client.get("/authentication/two_factor_qrcode")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert len(response.content) > 0


@pytest.mark.integration
async def test_verify_two_factor_with_wrong_code(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
    fake_cache_provider: FakeCacheProvider,
):
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateUserCommand(
                account="test_verify_two_factor_with_wrong_code_account",
                name="test_verify_two_factor_with_wrong_code_name",
                email="test_verify_two_factor_with_wrong_code_email@example.com",
                password="a1234567",
            )
        )
    assert (
        email_verification_code := fake_cache_provider.get(
            "email_verification:test_verify_two_factor_with_wrong_code_email@example.com"
        )
    ) is not None
    async for ctx in create_transaction_context("test_verify_two_factor_with_wrong_code_account"):
        await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))

    async with create_api_client("test_verify_two_factor_with_wrong_code_account") as api_client:
        response = await api_client.post(
            "/authentication/verify_two_factor", json={"code": "error!", "ip": "127.0.0.1"}
        )
    assert response.status_code == 400


@pytest.mark.integration
async def test_verify_two_factor_with_correct_code(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
    fake_cache_provider: FakeCacheProvider,
):
    two_factor_secret = pyotp.random_base32()
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateUserCommand(
                account="test_verify_two_factor_with_correct_code_account",
                name="test_verify_two_factor_with_correct_code_name",
                email="test_verify_two_factor_with_correct_code_email@example.com",
                password="a1234567",
                two_factor=two_factor_secret,
            )
        )
    assert (
        email_verification_code := fake_cache_provider.get(
            "email_verification:test_verify_two_factor_with_correct_code_email@example.com"
        )
    ) is not None
    async for ctx in create_transaction_context("test_verify_two_factor_with_correct_code_account"):
        await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))

    totp = pyotp.TOTP(two_factor_secret)
    async with create_api_client("test_verify_two_factor_with_correct_code_account") as api_client:
        response = await api_client.post(
            "/authentication/verify_two_factor",
            json={"code": totp.now(), "ip": "127.0.0.1"},
        )
    assert response.status_code == 204


@pytest.mark.integration
async def test_forgot_two_factor(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
    fake_email_provider: FakeEmailProvider,
    fake_cache_provider: FakeCacheProvider,
):
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateUserCommand(
                account="test_forgot_two_factor_account",
                name="test_forgot_two_factor_name",
                email="test_forgot_two_factor_email@example.com",
                password="a1234567",
            )
        )
    assert (
        email_verification_code := fake_cache_provider.get(
            "email_verification:test_forgot_two_factor_email@example.com"
        )
    ) is not None
    async for ctx in create_transaction_context("test_forgot_two_factor_account"):
        await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))

    async with create_api_client("test_forgot_two_factor_account") as api_client:
        response = await api_client.post("/authentication/forgot_two_factor")
    assert response.status_code == 204
    assert "test_forgot_two_factor_email@example.com" in fake_email_provider.sent_emails


@pytest.mark.integration
async def test_update_password_with_wrong_old_password(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
    fake_cache_provider: FakeCacheProvider,
):
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateUserCommand(
                account="test_update_password_with_wrong_old_password_account",
                name="test_update_password_with_wrong_old_password_name",
                email="test_update_password_with_wrong_old_password_email@example.com",
                password="a1234567",
            )
        )
    assert (
        email_verification_code := fake_cache_provider.get(
            "email_verification:test_update_password_with_wrong_old_password_email@example.com"
        )
    ) is not None
    async for ctx in create_transaction_context(
        "test_update_password_with_wrong_old_password_account"
    ):
        await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))

    async with create_api_client(
        "test_update_password_with_wrong_old_password_account"
    ) as api_client:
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
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
    fake_cache_provider: FakeCacheProvider,
):
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateUserCommand(
                account="test_update_password_with_correct_old_password_account",
                name="test_update_password_with_correct_old_password_name",
                email="test_update_password_with_correct_old_password_email@example.com",
                password="a1234567",
            )
        )
    assert (
        email_verification_code := fake_cache_provider.get(
            "email_verification:test_update_password_with_correct_old_password_email@example.com"
        )
    ) is not None
    async for ctx in create_transaction_context(
        "test_update_password_with_correct_old_password_account"
    ):
        await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))

    async with create_api_client(
        "test_update_password_with_correct_old_password_account"
    ) as api_client:
        response = await api_client.patch(
            "/authentication/update_password",
            json={
                "old_password": "a1234567",
                "new_password": "a12345678",
                "confirm_password": "a12345678",
            },
        )
    assert response.status_code == 204


@pytest.mark.integration
async def test_get_plants(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
    fake_cache_provider: FakeCacheProvider,
):
    plant: PlantDto | None = None

    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreatePlantCommand(plant_uid="test_get_plants_plant_uid", name="test_get_plants_name")
        )
        plants = await ctx.execute_query(GetPlantsQuery())
        plant = next((plant for plant in plants if plant.name == "test_get_plants_name"), None)
        await ctx.execute_command(
            CreateRoleCommand(
                name="test_get_plants_role_name",
                plant_ids=[plant.id for plant in plants],
            )
        )
        roles = await ctx.execute_query(GetCreatedRolesQuery())
        await ctx.execute_command(
            CreateUserCommand(
                account="test_get_plants_account",
                name="test_get_plants_name",
                email="test_get_plants_email@example.com",
                password="a1234567",
                role_ids=[role.id for role in roles],
            )
        )
    assert (
        email_verification_code := fake_cache_provider.get(
            "email_verification:test_get_plants_email@example.com"
        )
    ) is not None
    async for ctx in create_transaction_context("test_get_plants_account"):
        await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))

    async with create_api_client("test_get_plants_account") as api_client:
        response = await api_client.get("/authentication/plants")
    assert response.status_code == 200
    assert plant is not None
    assert response.json()[0] == {"id": str(plant.id), "name": plant.name}


@pytest.mark.integration
async def test_get_permissions(
    create_transaction_context: Callable[[str], AsyncGenerator[TransactionContext, None]],
    create_api_client: Callable[[str], AsyncClient],
    fake_cache_provider: FakeCacheProvider,
):
    async for ctx in create_transaction_context("root"):
        await ctx.execute_command(
            CreateRoleCommand(
                name="test_get_permissions_role_name",
                permissions=["custom_overview:view_page"],
            )
        )
        roles = await ctx.execute_query(GetCreatedRolesQuery())
        await ctx.execute_command(
            CreateUserCommand(
                account="test_get_permissions_account",
                name="test_get_permissions_name",
                email="test_get_permissions_email@example.com",
                password="a1234567",
                role_ids=[role.id for role in roles],
            )
        )
    assert (
        email_verification_code := fake_cache_provider.get(
            "email_verification:test_get_permissions_email@example.com"
        )
    ) is not None
    async for ctx in create_transaction_context("test_get_permissions_account"):
        await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))

    async with create_api_client("test_get_permissions_account") as api_client:
        response = await api_client.get("/authentication/permissions")
    assert response.status_code == 200
    assert (
        permission := PermissionRegistry.get_by_permission("custom_overview:view_page")
    ) is not None
    assert response.json()[0] == {
        "operation_en": permission.en_name,
        "operation_zh": permission.zh_name,
        "item_en_name": permission.module_item.en_name,
        "item_zh_name": permission.module_item.zh_name,
        "module_en_name": permission.module_item.module.en_name,
        "module_zh_name": permission.module_item.module.zh_name,
    }
