import json
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from io import BytesIO
import random
from typing import AsyncContextManager, ContextManager

import pytest
from faker import Faker
from httpx import AsyncClient
from src.conftest import FakeCacheProvider, FakeStorageProvider
from src.modules.authentication.application.commands import VerifyEmailCommand
from src.modules.identity.application.commands import CreateRoleCommand, CreateUserCommand
from src.modules.identity.application.dtos import RoleDto
from src.modules.identity.application.queries import GetCreatedRolesQuery
from src.modules.iot_infra.application.commands import (
    CreatePlantCommand,
    CreateScadaCommand,
    UploadScadaImageCommand,
)
from src.modules.iot_infra.application.dtos import PlantDto
from src.modules.iot_infra.application.queries import (
    GetPlantScadasQuery,
    GetPlantsQuery,
    GetScadaModulesQuery,
)
from src.modules.shared.domain.value_objects import FileObject
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure import TransactionContext

faker = Faker()


@pytest.fixture(scope="module")
async def setup_plant_for_scada_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
) -> PlantDto:
    async with create_transaction_context("root") as ctx:
        create_plant_command = CreatePlantCommand(
            plant_uid=faker.word().upper(), name=faker.unique.city(), city=faker.city()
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
async def setup_role_for_scada_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
) -> RoleDto:
    async with create_transaction_context("root") as ctx:
        create_role_command = CreateRoleCommand(
            name=faker.user_name(),
            permissions=[
                "scada_setting:view_page",
                "scada_setting:create_scada",
                "scada_setting:update_scada",
                "scada_setting:delete_scada",
            ],
            plant_ids=[setup_plant_for_scada_setting.id],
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
def setup_user_for_scada_setting(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_role_for_scada_setting: RoleDto,
    fake_cache_provider: FakeCacheProvider,
) -> Callable[[], AsyncContextManager[TransactionContext]]:
    @asynccontextmanager
    async def _make_transaction_context() -> AsyncGenerator[TransactionContext, None]:
        async with create_transaction_context("root") as ctx:
            create_user_command = CreateUserCommand(
                account=faker.user_name(),
                name=faker.user_name(),
                email=faker.email(),
                password="a1234567",
                role_ids=[setup_role_for_scada_setting.id],
            )
            await ctx.execute_command(create_user_command)

        async with create_transaction_context(create_user_command.account) as ctx:
            assert (
                email_verification_code := fake_cache_provider.get(
                    "email_verification:" + create_user_command.email
                )
            ) is not None
            await ctx.execute_command(VerifyEmailCommand(code=email_verification_code))
            ctx.metadata = {
                "account": create_user_command.account,
                "name": create_user_command.name,
            }
            yield ctx

    return _make_transaction_context


@pytest.mark.asyncio
async def test_get_plant_scadas(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

        create_scada_command = CreateScadaCommand(
            plant_id=setup_plant_for_scada_setting.id,
            name=faker.word(),
            page=faker.word(),
            path=faker.word(),
            active=faker.boolean(),
        )
        await ctx.execute_command(create_scada_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        scadas = await ctx.execute_query(
            GetPlantScadasQuery(plant_id=setup_plant_for_scada_setting.id)
        )
        assert (
            test_scada := next(
                (scada for scada in scadas if scada.name == create_scada_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as scada_setting_client:
        response = await scada_setting_client.get(
            f"/scada_setting/plants/{setup_plant_for_scada_setting.id}/scadas"
        )
    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["size"] == 10
    assert response.json()["total"] == 1
    assert response.json()["items"][0] == {
        "id": str(test_scada.id),
        "name": create_scada_command.name,
        "active": create_scada_command.active,
        "creator": metadata["name"],
        "created_at": test_scada.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


@pytest.mark.asyncio
async def test_get_scada_with_invalid_id(
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as scada_setting_client:
        response = await scada_setting_client.get(f"/scada_setting/scadas/{GenericUUID.next_id()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_single_scada(
    create_transaction_context: Callable[[str], AsyncContextManager[TransactionContext]],
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

        create_scada_command = CreateScadaCommand(
            plant_id=setup_plant_for_scada_setting.id,
            name=faker.word(),
            page=faker.word(),
            path=faker.word(),
            active=faker.boolean(),
        )
        await ctx.execute_command(create_scada_command)

    async with create_transaction_context(metadata["account"]) as ctx:
        scadas = await ctx.execute_query(
            GetPlantScadasQuery(plant_id=setup_plant_for_scada_setting.id)
        )
        assert (
            test_scada := next(
                (scada for scada in scadas if scada.name == create_scada_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as scada_setting_client:
        response = await scada_setting_client.get(f"/scada_setting/scadas/{test_scada.id}")
    assert response.status_code == 200
    assert response.json() == {
        "id": str(test_scada.id),
        "name": create_scada_command.name,
        "active": create_scada_command.active,
        "creator": metadata["name"],
        "created_at": test_scada.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "json_setting": None,
        "page": create_scada_command.page,
        "path": create_scada_command.path,
        "plant_id": str(setup_plant_for_scada_setting.id),
        "plant_name": setup_plant_for_scada_setting.name,
    }


@pytest.mark.asyncio
async def test_create_scada(
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as scada_setting_client:
        response = await scada_setting_client.post(
            f"/scada_setting/plants/{setup_plant_for_scada_setting.id}/scadas",
            json={
                "name": faker.word(),
                "page": faker.word(),
                "path": faker.word(),
                "active": faker.boolean(),
            },
        )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_update_scada(
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

        create_scada_command = CreateScadaCommand(
            plant_id=setup_plant_for_scada_setting.id,
            name=faker.word(),
            page=faker.word(),
            path=faker.word(),
            active=faker.boolean(),
        )
        await ctx.execute_command(create_scada_command)
        scadas = await ctx.execute_query(
            GetPlantScadasQuery(plant_id=setup_plant_for_scada_setting.id)
        )
        assert (
            test_scada_id := next(
                (scada.id for scada in scadas if scada.name == create_scada_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as scada_setting_client:
        response = await scada_setting_client.patch(
            f"/scada_setting/scadas/{test_scada_id}",
            json={
                "name": faker.word(),
                "page": faker.word(),
                "path": faker.word(),
                "active": faker.boolean(),
                "json_setting": json.dumps({faker.word(): faker.word() for _ in range(10)}),
            },
        )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_scada(
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

        create_scada_command = CreateScadaCommand(
            plant_id=setup_plant_for_scada_setting.id,
            name=faker.word(),
            page=faker.word(),
            path=faker.word(),
            active=faker.boolean(),
        )
        await ctx.execute_command(create_scada_command)
        scadas = await ctx.execute_query(
            GetPlantScadasQuery(plant_id=setup_plant_for_scada_setting.id)
        )
        assert (
            test_scada_id := next(
                (scada.id for scada in scadas if scada.name == create_scada_command.name), None
            )
        ) is not None
    with create_api_client(metadata["account"]) as plant_setting_client:
        response = await plant_setting_client.delete(f"/scada_setting/scadas/{test_scada_id}")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_get_scada_image(
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

        create_scada_command = CreateScadaCommand(
            plant_id=setup_plant_for_scada_setting.id,
            name=faker.word(),
            page=faker.word(),
            path=faker.word(),
            active=faker.boolean(),
        )
        await ctx.execute_command(create_scada_command)
        scadas = await ctx.execute_query(
            GetPlantScadasQuery(plant_id=setup_plant_for_scada_setting.id)
        )
        assert (
            test_scada_id := next(
                (scada.id for scada in scadas if scada.name == create_scada_command.name), None
            )
        ) is not None

        image_bytes = faker.image(image_format="png")

        upload_scada_image_command = UploadScadaImageCommand(
            scada_id=test_scada_id,
            image_id=str(GenericUUID.next_id()),
            file=FileObject(
                filename=faker.word(),
                content_type="image/png",
                stream=BytesIO(image_bytes),
                size=len(image_bytes),
            ),
        )
        await ctx.execute_command(upload_scada_image_command)

    with create_api_client(metadata["account"]) as scada_setting_client:
        response = await scada_setting_client.get(
            f"/scada_setting/scadas/{test_scada_id}/images/{upload_scada_image_command.image_id}"
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content == image_bytes


@pytest.mark.asyncio
async def test_upload_scada_image_invalid_content_type(
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

        create_scada_command = CreateScadaCommand(
            plant_id=setup_plant_for_scada_setting.id,
            name=faker.word(),
            page=faker.word(),
            path=faker.word(),
            active=faker.boolean(),
        )
        await ctx.execute_command(create_scada_command)
        scadas = await ctx.execute_query(
            GetPlantScadasQuery(plant_id=setup_plant_for_scada_setting.id)
        )
        assert (
            test_scada_id := next(
                (scada.id for scada in scadas if scada.name == create_scada_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as scada_setting_client:
        response = await scada_setting_client.post(
            f"/scada_setting/scadas/{test_scada_id}/images/{str(GenericUUID.next_id())}",
            files={"file": (faker.word(), faker.image(image_format="pdf"), "application/pdf")},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_upload_scada_image_invalid_file_size(
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

        create_scada_command = CreateScadaCommand(
            plant_id=setup_plant_for_scada_setting.id,
            name=faker.word(),
            page=faker.word(),
            path=faker.word(),
            active=faker.boolean(),
        )
        await ctx.execute_command(create_scada_command)
        scadas = await ctx.execute_query(
            GetPlantScadasQuery(plant_id=setup_plant_for_scada_setting.id)
        )
        assert (
            test_scada_id := next(
                (scada.id for scada in scadas if scada.name == create_scada_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as scada_setting_client:
        response = await scada_setting_client.post(
            f"/scada_setting/scadas/{test_scada_id}/images/{str(GenericUUID.next_id())}",
            files={"file": (faker.word(), faker.binary(length=1024 * 1024 * 10), "image/jpeg")},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_upload_scada_image(
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    setup_plant_for_scada_setting: PlantDto,
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
    fake_storage_provider: FakeStorageProvider,
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

        create_scada_command = CreateScadaCommand(
            plant_id=setup_plant_for_scada_setting.id,
            name=faker.word(),
            page=faker.word(),
            path=faker.word(),
            active=faker.boolean(),
        )
        await ctx.execute_command(create_scada_command)
        scadas = await ctx.execute_query(
            GetPlantScadasQuery(plant_id=setup_plant_for_scada_setting.id)
        )
        assert (
            test_scada_id := next(
                (scada.id for scada in scadas if scada.name == create_scada_command.name), None
            )
        ) is not None

    with create_api_client(metadata["account"]) as scada_setting_client:
        image_id = str(GenericUUID.next_id())
        response = await scada_setting_client.post(
            f"/scada_setting/scadas/{test_scada_id}/images/{image_id}",
            files={"file": (faker.word(), faker.image(image_format="png"), "image/png")},
        )
    assert response.status_code == 201
    assert f"{test_scada_id}/{image_id}" in fake_storage_provider.files["scada"]


@pytest.mark.asyncio
async def test_get_all_scada_modules(
    setup_user_for_scada_setting: Callable[[], AsyncContextManager[TransactionContext]],
    create_api_client: Callable[[str], ContextManager[AsyncClient]],
):
    async with setup_user_for_scada_setting() as ctx:
        metadata = ctx.metadata

    with create_api_client(metadata["account"]) as scada_setting_client:
        response = await scada_setting_client.get("/scada_setting/scada_modules")
    assert response.status_code == 200
