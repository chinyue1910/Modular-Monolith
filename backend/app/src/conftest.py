from collections import defaultdict
from collections.abc import AsyncGenerator, Callable, Generator
from contextlib import asynccontextmanager, contextmanager
from typing import Any, AsyncContextManager, ContextManager, cast, override

import numpy as np
import pytest
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient
from init import init_platform
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from src.api.main import get_application
from src.config import database_settings
from src.config.container import Container
from src.modules.authentication.application.queries import GetCurrentUserQuery
from src.modules.authentication.infrastructure.providers import JwtTokenProvider
from src.modules.notification.application.providers import (
    ConnectionProvider,
    EmailProvider,
    NotifyProvider,
)
from src.modules.notification.domain.value_object import NotifyMessage
from src.modules.notification.infrastructure import get_email_provider, get_notify_provider
from src.modules.shared.application.providers import CacheProvider, EmbedProvider, StorageProvider
from src.modules.shared.domain.value_objects import FileObject
from src.modules.shared.infrastructure import (
    get_cache_provider,
    get_embed_provider,
    get_storage_provider,
)
from src.seedwork.infrastructure import TransactionContext
from src.seedwork.infrastructure.database import Base


class FakeEmailProvider(EmailProvider):
    def __init__(self) -> None:
        self.sent_emails: dict[str, Any] = {}

    @override
    def send_email(
        self,
        to: str,
        subject: str,
        message: str | None = None,
        template: str | None = None,
        **kwargs: object,
    ) -> None:
        self.sent_emails[to] = {
            "to": to,
            "subject": subject,
            "message": message,
            "template": template,
            "kwargs": kwargs,
        }


class FakeCacheProvider(CacheProvider):
    def __init__(self) -> None:
        self.cache: dict[str, object] = {}

    @override
    def get(self, key: str) -> str | None:
        value = self.cache.get(key)
        return value if isinstance(value, str) else None

    @override
    def set_value(self, key: str, value: str, expire: int | None = None, nx: bool = False) -> bool:
        if nx and key in self.cache:
            return False
        self.cache[key] = value
        return True

    @override
    def ttl(self, key: str) -> int:
        return 0

    @override
    def get_set(self, key: str) -> set[str]:
        value = cast(set[str] | None, self.cache.get(key))
        return value if isinstance(value, set) else set()

    @override
    def add_to_set(self, key: str, *values: str) -> None:
        value = cast(set[str] | None, self.cache.get(key))
        if value is None:
            self.cache[key] = set(values)
        else:
            value.update(values)

    @override
    def increment(self, key: str) -> int:
        value = cast(int | None, self.cache.get(key))
        if value is None:
            self.cache[key] = 1
            return 1
        self.cache[key] = value + 1
        return value + 1

    @override
    def expire(self, key: str, expire: int) -> None:
        pass

    @override
    def delete(self, key: str) -> None:
        if key in self.cache:
            del self.cache[key]


class FakeNotifyProvider(NotifyProvider):
    def __init__(self) -> None:
        self.sent_messages: dict[str, Any] = {}

    @override
    async def connect(self, access_token: str, connection: ConnectionProvider) -> None:
        pass

    @override
    def disconnect(self, connection: ConnectionProvider) -> None:
        pass

    @override
    async def send_personal_message(self, access_token: str, message: NotifyMessage) -> None:
        self.sent_messages[access_token] = message

    @override
    async def send_broadcast_message(self, account: str, message: NotifyMessage) -> None:
        self.sent_messages[account] = message


class FakeStorageProvider(StorageProvider):
    def __init__(self) -> None:
        self.files: defaultdict[str, dict[str, FileObject]] = defaultdict(dict)

    @override
    def set_bucket_lifecycle(self, bucket: str, days: int) -> None:
        pass

    @override
    def check_file_exists(self, bucket: str, file_path: str) -> bool:
        return file_path in self.files[bucket]

    @override
    def get_file(self, bucket: str, file_path: str) -> FileObject:
        return self.files[bucket][file_path]

    @override
    def upload_file(self, bucket: str, file: FileObject, object_name: str) -> None:
        self.files[bucket][object_name] = file


class FakeEmbedProvider(EmbedProvider):
    @override
    def embed(self, content: str, output_dimensionality: int = 768) -> list[float]:
        return np.random.randn(output_dimensionality).tolist()


@pytest.fixture(scope="session")
def engine() -> Generator[Engine, None, None]:
    engine = create_engine(str(database_settings.SQLALCHEMY_DATABASE_URI))
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def fake_email_provider() -> EmailProvider:
    return FakeEmailProvider()


@pytest.fixture(scope="session")
def fake_cache_provider() -> CacheProvider:
    return FakeCacheProvider()


@pytest.fixture(scope="session")
def fake_notify_provider() -> NotifyProvider:
    return FakeNotifyProvider()


@pytest.fixture(scope="session")
def fake_storage_provider() -> StorageProvider:
    return FakeStorageProvider()


@pytest.fixture(scope="session")
def fake_embed_provider() -> EmbedProvider:
    return FakeEmbedProvider()


@pytest.fixture(scope="session")
def api(
    fake_email_provider: EmailProvider,
    fake_cache_provider: CacheProvider,
    fake_notify_provider: NotifyProvider,
    fake_storage_provider: StorageProvider,
    fake_embed_provider: EmbedProvider,
) -> FastAPI:
    app = get_application()
    app.dependency_overrides[get_email_provider] = lambda: fake_email_provider
    app.dependency_overrides[get_cache_provider] = lambda: fake_cache_provider
    app.dependency_overrides[get_notify_provider] = lambda: fake_notify_provider
    app.dependency_overrides[get_storage_provider] = lambda: fake_storage_provider
    app.dependency_overrides[get_embed_provider] = lambda: fake_embed_provider
    return app


@pytest.fixture(scope="session")
def create_api_client(api: FastAPI) -> Callable[[str], ContextManager[AsyncClient]]:
    @contextmanager
    def _make_client(account: str) -> Generator[AsyncClient, None, None]:
        access_token = JwtTokenProvider().create_access_token(subject=account)
        client = AsyncClient(
            transport=ASGITransport(app=api),
            base_url="http://test",
            headers={"Authorization": f"bearer {access_token}"},
        )
        yield client

    return _make_client


@pytest.fixture(scope="session")
def create_transaction_context(
    api: FastAPI,
) -> Callable[[str], AsyncContextManager[TransactionContext]]:
    @asynccontextmanager
    async def _make_transaction_context(account: str) -> AsyncGenerator[TransactionContext, None]:
        container = cast(Container, api.container)  # pyright: ignore[reportAttributeAccessIssue]
        fake_request = Request({"type": "http", "headers": [], "query_string": "", "app": api})
        token = container.active_request.set(fake_request)
        try:
            access_token = JwtTokenProvider().create_access_token(subject=account)
            _ = container.application.on_publish_scheduled_event(None)
            async with container.application.transaction_context() as ctx:
                current_user = await ctx.execute_query(GetCurrentUserQuery(token=access_token))
                container.active_request.get().state.current_user_id = current_user.id
                container.active_request.get().state.access_token = access_token
                ctx.metadata = {
                    "id": str(current_user.id),
                    "account": current_user.account,
                    "name": current_user.name,
                    "access_token": access_token,
                }
                yield ctx
        finally:
            container.active_request.reset(token)

    return _make_transaction_context


@pytest.fixture(scope="session", autouse=True)
async def setup(engine: Engine):
    with engine.begin() as conn:
        _ = conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE;"))
        _ = conn.execute(text("CREATE SCHEMA IF NOT EXISTS public;"))
        _ = conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector SCHEMA public;"))
        Base.metadata.create_all(conn)

    with Session(engine) as session:
        await init_platform(session=session)
        session.commit()
