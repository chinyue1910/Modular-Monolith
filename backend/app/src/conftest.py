from typing import cast

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from init import init_admin, init_platform, link_all_to_root_role
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session
from collections.abc import Generator

from src.api.main import get_application
from src.config import database_settings, redis_settings
from src.config.container import Container
from src.modules.authentication.application.queries import GetCurrentUserQuery
from src.modules.authentication.infrastructure.providers import JwtTokenProvider
from src.modules.shared.infrastructure.providers import RedisCacheProvider
from src.seedwork.infrastructure import Application
from src.seedwork.infrastructure.database import Base

redis_cache_provider = RedisCacheProvider(
    host=redis_settings.REDIS_ADDRESS,
    port=redis_settings.REDIS_PORT,
    db=redis_settings.REDIS_DB,
)


@pytest.fixture(scope="session")
def engine() -> Generator[Engine, None, None]:
    engine = create_engine(str(database_settings.SQLALCHEMY_DATABASE_URI), echo=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="module", autouse=True)
@pytest.mark.asyncio
async def setup(engine: Engine):
    with engine.begin() as conn:
        _ = conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE;"))
        _ = conn.execute(text("CREATE SCHEMA IF NOT EXISTS public;"))
        Base.metadata.create_all(conn)

    redis_cache_provider.flushall()

    with Session(engine) as session:
        root_user_id = await init_platform(session=session)
        for _ in range(3):
            session.info["user_id"] = root_user_id
            await init_admin(session=session)
        await link_all_to_root_role(session=session)
        session.commit()


@pytest.fixture
def db_session(engine: Engine):
    with Session(engine) as session:
        yield session


@pytest.fixture(scope="session")
def api() -> FastAPI:
    return get_application()


@pytest.fixture
def api_client(api: FastAPI) -> TestClient:
    return TestClient(api)


@pytest.fixture(scope="session")
async def root_app(api: FastAPI) -> Application:
    fake_request = Request({"type": "http", "headers": [], "query_string": ""})
    container = cast(Container, api.container)  # pyright: ignore[reportAttributeAccessIssue]
    container.application.set_request(fake_request)
    access_token = JwtTokenProvider().create_access_token(subject="root")
    query = GetCurrentUserQuery(token=access_token)
    current_user = await container.application.execute_query(query)
    container.application.session.info["user_id"] = current_user
    return container.application


@pytest.fixture
def root_api_client(api: FastAPI) -> TestClient:
    token_provider = JwtTokenProvider()
    access_token = token_provider.create_access_token(subject="root")
    headers = {"Authorization": f"bearer {access_token}"}
    return TestClient(api, headers=headers)
