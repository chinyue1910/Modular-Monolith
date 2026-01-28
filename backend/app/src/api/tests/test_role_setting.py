from collections.abc import AsyncGenerator, Callable
from typing import Any, AsyncContextManager, ContextManager
from contextlib import asynccontextmanager

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider, FakeEmailProvider, FakeNotifyProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto, UserDto
from src.modules.identity.application.queries import GetCreatedRolesQuery, GetRoleQuery
from src.modules.identity.domain.value_objects import AlarmLevel
from src.modules.iot_infra.application.dtos import PlantDto, ScadaDto
from src.modules.iot_infra.application.queries import GetPlantsQuery, GetPlantScadasQuery
from src.seedwork.domain.exceptions import BusinessRuleValidationException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure import Application, TransactionContext
from src.modules.iot_infra.application.commands import CreatePlantCommand, CreateScadaCommand
from src.seedwork.domain.registries import PermissionRegistry

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_role_setting(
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
async def setup_scada_for_role_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_role_setting: PlantDto,
) -> ScadaDto:
    async with create_transaction_context("root") as ctx:
        create_scada_command = CreateScadaCommand(
            plant_id=setup_plant_for_role_setting.id,
            name=faker.company(),
            page=faker.uri_page(),
            path=faker.uri_path(),
        )
        await ctx.execute_command(create_scada_command)
        scadas = await ctx.execute_query(
            GetPlantScadasQuery(plant_id=setup_plant_for_role_setting.id)
        )
        assert (
            scada := next(
                (scada for scada in scadas if scada.name == create_scada_command.name), None
            )
        ) is not None
        return scada


@pytest.fixture(scope="module")
async def setup_role_for_role_setting(
    setup_plant_for_role_setting: PlantDto,
    setup_scada_for_role_setting: ScadaDto,
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=[
                "role_setting:view_page",
                "role_setting:create_role",
                "role_setting:update_role",
                "role_setting:delete_role",
            ],
            plant_ids=[setup_plant_for_role_setting.id],
            scada_ids=[setup_scada_for_role_setting.id],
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
def setup_user_for_role_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    fake_cache_provider: FakeCacheProvider,
    setup_role_for_role_setting: RoleDto,
) -> Callable[[], AsyncContextManager[TransactionContext]]:
    @asynccontextmanager
    async def _make_transaction_context() -> AsyncGenerator[TransactionContext, None]:
        account = faker.user_name()
        email = faker.email()
        async with create_transaction_context("root") as ctx:
            command = CreateUserCommand(
                account=account,
                name=faker.user_name(),
                email=email,
                password="a1234567",
                role_ids=[setup_role_for_role_setting.id],
            )
            await ctx.execute_command(command)

        async with create_transaction_context(account) as ctx:
            assert (
                email_verification_code := fake_cache_provider.get("email_verification:" + email)
            ) is not None
            await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))
            ctx.metadata = {"account": account}
            yield ctx

    return _make_transaction_context


@pytest.mark.asyncio
async def test_get_all_created_roles(
    setup_user_for_role_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    test_role: RoleDto | None = None

    async with setup_user_for_role_setting() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(name=faker.user_name())
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as role_setting_client:
        response = await role_setting_client.get("/role_setting/created_roles")
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_role.id),
        "name": test_role.name,
        "active": test_role.active,
        "creator": test_role.creator,
    }


@pytest.mark.asyncio
async def test_get_role_invalid_id(
    setup_user_for_role_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_role_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as role_setting_client:
        response = await role_setting_client.get(f"/role_setting/roles/{GenericUUID.next_id()}")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_get_role_by_id(
    setup_user_for_role_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_role_setting: PlantDto,
    setup_scada_for_role_setting: ScadaDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    test_role: RoleDto | None = None

    async with setup_user_for_role_setting() as ctx:
        metadata = ctx.metadata

        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=["role_setting:view_page"],
            plant_ids=[setup_plant_for_role_setting.id],
            scada_ids=[setup_scada_for_role_setting.id],
        )
        await ctx.execute_command(create_role_command)
        created_roles = await ctx.execute_query(GetCreatedRolesQuery())
        assert (
            test_role := next(
                (role for role in created_roles if role.name == create_role_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as role_setting_client:
        response = await role_setting_client.get(f"/role_setting/roles/{test_role.id}")
    assert response.status_code == 200
    assert response.json()["id"] == str(test_role.id)
    assert response.json()["name"] == test_role.name
    assert response.json()["active"] == test_role.active
    assert response.json()["creator"] == test_role.creator
    assert (
        permission := PermissionRegistry.get_by_permission("role_setting:view_page")
    ) is not None
    assert response.json()["permissions"][0] == {
        "operation_en": permission.en_name,
        "operation_zh": permission.zh_name,
        "item_en_name": permission.module_item.en_name,
        "item_zh_name": permission.module_item.zh_name,
        "module_en_name": permission.module_item.module.en_name,
        "module_zh_name": permission.module_item.module.zh_name,
    }
    assert response.json()["plants"][0] == {
        "id": str(setup_plant_for_role_setting.id),
        "name": setup_plant_for_role_setting.name,
    }
    assert response.json()["scadas"][0] == {
        "id": str(setup_scada_for_role_setting.id),
        "name": setup_scada_for_role_setting.name,
    }


@pytest.mark.asyncio
async def test_get_assignable_plants(
    setup_user_for_role_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_role_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_role_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as role_setting_client:
        response = await role_setting_client.get("/role_setting/plants")
    assert response.status_code == 200
    assert response.json()[0] == {
        "id": str(setup_plant_for_role_setting.id),
        "name": setup_plant_for_role_setting.name,
    }


@pytest.mark.asyncio
async def test_get_assignable_permissions(
    setup_user_for_role_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_role_for_role_setting: RoleDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    metadata: dict[str, Any] = {}

    async with setup_user_for_role_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as role_setting_client:
        response = await role_setting_client.get("/role_setting/permissions")
    assert response.status_code == 200

    actual_sorted = sorted(response.json(), key=lambda x: x["operation_en"])
    expected_sorted = sorted(
        {
            f"{permission.module_item_en_name}:{permission.operation_en_name}": {
                "operation_en": permission.operation_en_name,
                "operation_zh": permission.operation_zh_name,
                "item_en_name": permission.module_item_en_name,
                "item_zh_name": permission.module_item_zh_name,
                "module_en_name": permission.module_en_name,
                "module_zh_name": permission.module_zh_name,
            }
            for permission in setup_role_for_role_setting.permissions
        }.values(),
        key=lambda x: x["operation_en"],
    )
    assert actual_sorted == expected_sorted


# @pytest.mark.asyncio
# async def test_get_assignable_scadas(
#     role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
# ):
#     response = await role_setting_client.get("/role_setting/scadas")
#     assert response.status_code == 200

#     actual_sorted = sorted(response.json(), key=lambda x: x["id"])
#     expected_sorted = sorted(
#         {
#             scada.id: {"id": str(scada.id), "name": scada.name}
#             for role in setup_role_setting["roles"]
#             for scada in role["scadas"]
#         }.values(),
#         key=lambda x: x["id"],
#     )
#     assert actual_sorted == expected_sorted


# @pytest.mark.asyncio
# async def test_create_role_with_duplicate_name(
#     role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
# ):
#     response = await role_setting_client.post(
#         "/role_setting/roles",
#         json={
#             "name": "role1",
#             "active": True,
#             "permissions": [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting["roles"][0]["permissions"]
#             ],
#             "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]],
#             "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]],
#         },
#     )
#     assert response.status_code == 400


# @pytest.mark.asyncio
# async def test_create_role_with_invalid_permission(
#     role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
# ):
#     response = await role_setting_client.post(
#         "/role_setting/roles",
#         json={
#             "name": "role2",
#             "active": True,
#             "permissions": ["invalid_permission"],
#             "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]],
#             "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]],
#         },
#     )
#     assert response.status_code == 400


# @pytest.mark.asyncio
# async def test_create_role_with_invalid_plant_id(
#     role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
# ):
#     response = await role_setting_client.post(
#         "/role_setting/roles",
#         json={
#             "name": "role2",
#             "active": True,
#             "permissions": [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting["roles"][0]["permissions"]
#             ],
#             "plant_ids": [str(GenericUUID.next_id())],
#             "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]],
#         },
#     )
#     assert response.status_code == 400


# @pytest.mark.asyncio
# async def test_create_role_with_invalid_scada_id(
#     role_setting_client: AsyncClient, setup_role_setting: dict[str, Any]
# ):
#     response = await role_setting_client.post(
#         "/role_setting/roles",
#         json={
#             "name": "role2",
#             "active": True,
#             "permissions": [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting["roles"][0]["permissions"]
#             ],
#             "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]],
#             "scada_ids": [str(GenericUUID.next_id())],
#         },
#     )
#     assert response.status_code == 400


# @pytest.mark.asyncio
# async def test_create_role(
#     create_app: Callable[[str], AsyncGenerator[Application, None]],
#     role_setting_client: AsyncClient,
#     setup_role_setting: dict[str, Any],
# ):
#     response = await role_setting_client.post(
#         "/role_setting/roles",
#         json={
#             "name": "role2",
#             "active": True,
#             "permissions": [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting["roles"][0]["permissions"]
#             ],
#             "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]],
#             "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]],
#         },
#     )
#     assert response.status_code == 201

#     async for app in create_app(setup_role_setting["account"]):
#         created_roles = await app.execute(GetCreatedRolesQuery())
#         role = next((role for role in created_roles if role.name == "role2"))
#         assert role.active is True
#         assert set(
#             [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in role.permissions
#             ]
#         ) == set(
#             [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting["roles"][0]["permissions"]
#             ]
#         )
#         assert set([str(plant.id) for plant in role.plants]) == set(
#             [str(plant.id) for plant in setup_role_setting["roles"][0]["plants"]]
#         )
#         assert set([str(scada.id) for scada in role.scadas]) == set(
#             [str(scada.id) for scada in setup_role_setting["roles"][0]["scadas"]]
#         )


# @pytest.mark.asyncio
# async def test_update_role_with_duplicate_name(
#     create_app: Callable[[str], AsyncGenerator[Application, None]],
#     role_setting_client: AsyncClient,
#     setup_role_setting: dict[str, Any],
#     setup_role_setting_create: dict[str, Any],
# ):
#     async for app in create_app(setup_role_setting["account"]):
#         command = CreateRoleCommand(
#             name="role3",
#             active=True,
#             permissions=[
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting_create["permissions"]
#             ],
#             plant_ids=[plant.id for plant in setup_role_setting_create["plants"]],
#             scada_ids=[scada.id for scada in setup_role_setting_create["scadas"]],
#         )
#         await app.execute(command)

#     response = await role_setting_client.patch(
#         f"/role_setting/roles/{setup_role_setting_create['id']}",
#         json={
#             "name": "role3",
#             "active": True,
#             "permissions": [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting_create["permissions"]
#             ],
#             "plant_ids": [str(plant.id) for plant in setup_role_setting_create["plants"]],
#             "scada_ids": [str(scada.id) for scada in setup_role_setting_create["scadas"]],
#         },
#     )
#     assert response.status_code == 400


# @pytest.mark.asyncio
# async def test_update_role_with_invalid_permission(
#     role_setting_client: AsyncClient,
#     setup_role_setting: dict[str, Any],
#     setup_role_setting_create: dict[str, Any],
# ):
#     response = await role_setting_client.patch(
#         f"/role_setting/roles/{setup_role_setting_create['id']}",
#         json={
#             "name": setup_role_setting_create["name"],
#             "active": True,
#             "permissions": ["invalid_permission"],
#             "plant_ids": [str(plant.id) for plant in setup_role_setting["roles"][1]["plants"]],
#             "scada_ids": [str(scada.id) for scada in setup_role_setting["roles"][1]["scadas"]],
#         },
#     )
#     assert response.status_code == 400


# @pytest.mark.asyncio
# async def test_update_role_with_invalid_plant_id(
#     role_setting_client: AsyncClient,
#     setup_role_setting_create: dict[str, Any],
# ):
#     response = await role_setting_client.patch(
#         f"/role_setting/roles/{setup_role_setting_create['id']}",
#         json={
#             "name": setup_role_setting_create["name"],
#             "active": True,
#             "permissions": [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting_create["permissions"]
#             ],
#             "plant_ids": [str(GenericUUID.next_id())],
#             "scada_ids": [str(scada.id) for scada in setup_role_setting_create["scadas"]],
#         },
#     )
#     assert response.status_code == 400


# @pytest.mark.asyncio
# async def test_update_role_with_invalid_scada_id(
#     role_setting_client: AsyncClient,
#     setup_role_setting_create: dict[str, Any],
# ):
#     response = await role_setting_client.patch(
#         f"/role_setting/roles/{setup_role_setting_create['id']}",
#         json={
#             "name": setup_role_setting_create["name"],
#             "active": True,
#             "permissions": [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting_create["permissions"]
#             ],
#             "plant_ids": [str(plant.id) for plant in setup_role_setting_create["plants"]],
#             "scada_ids": [str(GenericUUID.next_id())],
#         },
#     )
#     assert response.status_code == 400


# @pytest.mark.asyncio
# async def test_update_role(
#     create_app: Callable[[str], AsyncGenerator[Application, None]],
#     role_setting_client: AsyncClient,
#     setup_role_setting: dict[str, Any],
#     setup_role_setting_create: dict[str, Any],
# ):
#     response = await role_setting_client.patch(
#         f"/role_setting/roles/{setup_role_setting_create['id']}",
#         json={
#             "name": setup_role_setting_create["name"],
#             "active": True,
#             "permissions": [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting_create["permissions"]
#             ],
#             "plant_ids": [str(plant.id) for plant in setup_role_setting_create["plants"]],
#             "scada_ids": [str(scada.id) for scada in setup_role_setting_create["scadas"]],
#         },
#     )
#     assert response.status_code == 204

#     async for app in create_app(setup_role_setting["account"]):
#         updated_role = await app.execute(GetRoleQuery(setup_role_setting_create["id"]))
#         assert updated_role.name == setup_role_setting_create["name"]
#         assert updated_role.active is True
#         assert set(
#             [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in updated_role.permissions
#             ]
#         ) == set(
#             [
#                 f"{permission.module_item_en_name}:{permission.operation_en_name}"
#                 for permission in setup_role_setting_create["permissions"]
#             ]
#         )
#         assert set([str(plant.id) for plant in updated_role.plants]) == set(
#             [str(plant.id) for plant in setup_role_setting_create["plants"]]
#         )
#         assert set([str(scada.id) for scada in updated_role.scadas]) == set(
#             [str(scada.id) for scada in setup_role_setting_create["scadas"]]
#         )


# @pytest.mark.asyncio
# async def test_delete_role(
#     create_app: Callable[[str], AsyncGenerator[Application, None]],
#     role_setting_client: AsyncClient,
#     setup_role_setting: dict[str, Any],
#     setup_role_setting_create: dict[str, Any],
# ):
#     response = await role_setting_client.delete(
#         f"/role_setting/roles/{setup_role_setting_create['id']}"
#     )
#     assert response.status_code == 204

#     async for app in create_app(setup_role_setting["account"]):
#         with pytest.raises(BusinessRuleValidationException):
#             _ = await app.execute(GetRoleQuery(setup_role_setting_create["id"]))
