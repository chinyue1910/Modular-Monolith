from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import Any, AsyncContextManager, ContextManager

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider, FakeEmailProvider, FakeNotifyProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto, UserDto
from src.modules.identity.application.queries import GetCreatedRolesQuery, GetDescendantsQuery
from src.modules.identity.domain.value_objects import AlarmLevel
from src.modules.iot_infra.application.commands import CreatePlantCommand
from src.modules.iot_infra.application.dtos import PlantDto
from src.modules.iot_infra.application.queries import GetPlantsQuery
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_user_manage(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
) -> PlantDto:
    async with create_transaction_context("root") as ctx:
        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city()
        )
        await ctx.execute_command(create_plant_command)
        plants = await ctx.execute_query(GetPlantsQuery())
        assert (
            plant := next(
                (plant for plant in plants if plant.name == create_plant_command.name), None
            )
        ) is not None
        return plant


@pytest.fixture(scope="module")
async def setup_role_for_user_manage(
    setup_plant_for_user_manage: PlantDto,
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=[
                "user_manage:view_page",
                "user_manage:create_user",
                "user_manage:update_user",
                "user_manage:delete_user",
                "user_manage:reset_password",
            ],
            plant_ids=[setup_plant_for_user_manage.id],
        )
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None
        return role


@pytest.fixture(scope="module")
def setup_user_for_user_manage(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    fake_cache_provider: FakeCacheProvider,
    setup_role_for_user_manage: RoleDto,
) -> Callable[[], AsyncContextManager[TransactionContext]]:
    @asynccontextmanager
    async def _make_transaction_context() -> AsyncGenerator[TransactionContext, None]:
        test_account = faker.user_name()
        test_email = faker.email()
        async with create_transaction_context("root") as ctx:
            command = CreateUserCommand(
                account=test_account,
                name=faker.user_name(),
                email=test_email,
                password="a1234567",
                role_ids=[setup_role_for_user_manage.id],
            )
            await ctx.execute_command(command)

        async with create_transaction_context(test_account) as ctx:
            assert (
                email_verification_code := fake_cache_provider.get(
                    "email_verification:" + test_email
                )
            ) is not None
            await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))
            ctx.metadata = {"account": test_account}
            yield ctx

    return _make_transaction_context


@pytest.mark.asyncio
async def test_get_all_users(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_user_manage: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    test_user: UserDto | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(
            name=faker.user_name(), plant_ids=[setup_plant_for_user_manage.id]
        )
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

        create_user_command = CreateUserCommand(
            account=faker.user_name(),
            name=faker.user_name(),
            email=faker.email(),
            password="a1234567",
            role_ids=[test_role.id],
        )
        await ctx.execute_command(create_user_command)
        users = await ctx.execute_query(GetDescendantsQuery())
        assert (
            test_user := next(
                (user for user in users if user.account == create_user_command.account), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.get("/user_manage/users")
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == str(test_user.id)
    assert response.json()["items"][0]["account"] == test_user.account
    assert response.json()["items"][0]["name"] == test_user.name
    assert response.json()["items"][0]["plants"][0] == {
        "id": str(setup_plant_for_user_manage.id),
        "name": setup_plant_for_user_manage.name,
    }
    assert response.json()["items"][0]["roles"][0] == {
        "id": str(test_role.id),
        "name": test_role.name,
    }


@pytest.mark.asyncio
async def test_get_user_out_of_descendants(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.get(f"/user_manage/users/{GenericUUID.next_id()}")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_get_single_user(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_user_manage: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    test_user: UserDto | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(
            name=faker.user_name(), plant_ids=[setup_plant_for_user_manage.id]
        )
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

        create_user_command = CreateUserCommand(
            account=faker.user_name(),
            name=faker.user_name(),
            email=faker.email(),
            password="a1234567",
            role_ids=[test_role.id],
        )
        await ctx.execute_command(create_user_command)
        users = await ctx.execute_query(GetDescendantsQuery())
        assert (
            test_user := next(
                (user for user in users if user.account == create_user_command.account), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.get(f"/user_manage/users/{test_user.id}")
    assert response.status_code == 200
    assert response.json()["id"] == str(test_user.id)
    assert response.json()["account"] == test_user.account
    assert response.json()["name"] == test_user.name
    assert response.json()["email"] == test_user.email
    assert response.json()["plants"][0] == {
        "id": str(setup_plant_for_user_manage.id),
        "name": setup_plant_for_user_manage.name,
    }
    assert response.json()["roles"][0] == {
        "id": str(test_role.id),
        "name": test_role.name,
    }


@pytest.mark.asyncio
async def test_get_created_roles(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    test_role: RoleDto | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(name=faker.user_name())
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.get("/user_manage/created_roles")
    assert response.status_code == 200
    assert response.json()[0] == {"id": str(test_role.id), "name": test_role.name}


@pytest.mark.asyncio
async def test_create_user_with_duplicate_account(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    test_account = faker.user_name()
    test_role_id: GenericUUID | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(name=faker.user_name())
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role_id := next(
                (role.id for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

        await ctx.execute_command(
            CreateUserCommand(
                account=test_account,
                name=faker.user_name(),
                email=faker.email(),
                password="a1234567",
                role_ids=[test_role_id],
            )
        )

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post(
            "/user_manage/users",
            json={
                "account": test_account,
                "name": faker.user_name(),
                "email": faker.email(),
                "password": "a1234567",
                "role_ids": [str(test_role_id)],
            },
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_user_with_invalid_role_ids(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post(
            "/user_manage/users",
            json={
                "account": faker.user_name(),
                "name": faker.user_name(),
                "email": faker.email(),
                "password": "a1234567",
                "role_ids": [str(GenericUUID.next_id())],
            },
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_user(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
    fake_email_provider: FakeEmailProvider,
):
    metadata: dict[str, Any] | None = None

    test_role_id: GenericUUID | None = None
    test_email = faker.email()

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(name=faker.user_name())
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role_id := next(
                (role.id for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.post(
            "/user_manage/users",
            json={
                "account": faker.user_name(),
                "name": faker.user_name(),
                "email": test_email,
                "password": "a1234567",
                "role_ids": [str(test_role_id)],
            },
        )
    assert response.status_code == 201

    assert test_email in fake_email_provider.sent_emails


@pytest.mark.asyncio
async def test_get_assignable_roles(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    test_user: UserDto | None = None
    test_role: RoleDto | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(name=faker.user_name())
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

        create_user_command = CreateUserCommand(
            account=faker.user_name(),
            name=faker.user_name(),
            email=faker.email(),
            password="a1234567",
            role_ids=[test_role.id],
        )
        await ctx.execute_command(create_user_command)
        users = await ctx.execute_query(GetDescendantsQuery())
        assert (
            test_user := next(
                (user for user in users if user.account == create_user_command.account), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.get(f"/user_manage/users/{test_user.id}/assignable_roles")
    assert response.status_code == 200
    assert response.json()[0] == {"id": str(test_role.id), "name": test_role.name}


@pytest.mark.asyncio
async def test_update_user_with_invalid_role_ids(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    test_user: UserDto | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(name=faker.user_name())
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

        create_user_command = CreateUserCommand(
            account=faker.user_name(),
            name=faker.user_name(),
            email=faker.email(),
            password="a1234567",
            role_ids=[test_role.id],
        )
        await ctx.execute_command(create_user_command)
        users = await ctx.execute_query(GetDescendantsQuery())
        assert (
            test_user := next(
                (user for user in users if user.account == create_user_command.account), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.patch(
            f"/user_manage/users/{test_user.id}",
            json={
                "name": faker.user_name(),
                "email": faker.email(),
                "alarm_level": AlarmLevel.MEDIUM,
                "role_ids": [str(GenericUUID.next_id())],
            },
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_user(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
    fake_notify_provider: FakeNotifyProvider,
):
    metadata: dict[str, Any] | None = None

    test_user: UserDto | None = None
    test_role: RoleDto | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(name=faker.user_name())
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

        create_user_command = CreateUserCommand(
            account=faker.user_name(),
            name=faker.user_name(),
            email=faker.email(),
            password="a1234567",
            role_ids=[test_role.id],
        )
        await ctx.execute_command(create_user_command)
        users = await ctx.execute_query(GetDescendantsQuery())
        assert (
            test_user := next(
                (user for user in users if user.account == create_user_command.account), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.patch(
            f"/user_manage/users/{test_user.id}",
            json={
                "name": faker.user_name(),
                "email": faker.email(),
                "alarm_level": AlarmLevel.MEDIUM,
                "role_ids": [str(test_role.id)],
            },
        )
    assert response.status_code == 204

    assert test_user.account in fake_notify_provider.sent_messages


@pytest.mark.asyncio
async def test_reset_password(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    test_user: UserDto | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(name=faker.user_name())
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

        create_user_command = CreateUserCommand(
            account=faker.user_name(),
            name=faker.user_name(),
            email=faker.email(),
            password="a1234567",
            role_ids=[test_role.id],
        )
        await ctx.execute_command(create_user_command)
        users = await ctx.execute_query(GetDescendantsQuery())
        assert (
            test_user := next(
                (user for user in users if user.account == create_user_command.account), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.patch(
            f"/user_manage/reset_password/{test_user.id}",
            json={"password": "a123456789"},
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_manager(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    root_user_id: GenericUUID | None = None

    async with create_transaction_context("root") as ctx:
        root_user_id = ctx.active_request.state.current_user_id

    assert root_user_id is not None

    with create_api_client("root") as api_client:
        response = await api_client.delete(f"/user_manage/users/{root_user_id}")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_delete_user(
    setup_user_for_user_manage: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] | None = None

    test_user: UserDto | None = None

    async with setup_user_for_user_manage() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(name=faker.user_name())
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

        create_user_command = CreateUserCommand(
            account=faker.user_name(),
            name=faker.user_name(),
            email=faker.email(),
            password="a1234567",
            role_ids=[test_role.id],
        )
        await ctx.execute_command(create_user_command)
        users = await ctx.execute_query(GetDescendantsQuery())
        assert (
            test_user := next(
                (user for user in users if user.account == create_user_command.account), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as api_client:
        response = await api_client.delete(f"/user_manage/users/{test_user.id}")
    assert response.status_code == 204
