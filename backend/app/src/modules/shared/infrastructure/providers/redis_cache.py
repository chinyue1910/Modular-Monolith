from typing import Set

from redis import Redis

from ...application.providers import CacheProvider


class RedisCacheProvider(CacheProvider):
    def __init__(self, host: str, port: int, db: int, password: str | None = None) -> None:
        self._client = Redis(host=host, port=port, db=db, password=password, decode_responses=True)

    def get(self, key: str) -> str | None:
        with self._client as client:
            result = client.get(key)
            return result if isinstance(result, str) else None

    def set(self, key: str, value: str, expire: int = 0) -> None:
        with self._client as client:
            client.set(key, value, ex=expire)

    def ttl(self, key: str) -> int:
        with self._client as client:
            result = client.ttl(key)
            return result if isinstance(result, int) else -2

    def get_set(self, key: str) -> Set[str]:
        with self._client as client:
            result = client.smembers(key)
            return result if isinstance(result, set) else set()

    def add_to_set(self, key: str, *values: str) -> None:
        with self._client as client:
            client.sadd(key, *values)

    def expire(self, key: str, expire: int) -> None:
        with self._client as client:
            client.expire(key, expire)

    def delete(self, key: str) -> None:
        with self._client as client:
            client.delete(key)

    def flushall(self) -> None:
        with self._client as client:
            client.flushall()
