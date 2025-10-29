from typing import overload

from ...domain.entities import Entity
from ...domain.repositories import GenericRepository
from ...domain.value_objects import GenericUUID


class InMemoryRepository(GenericRepository[Entity]):
    def __init__(self) -> None:
        self.objects: dict[GenericUUID, Entity] = {}

    async def get_by_id(self, entity_id: GenericUUID, skip_filter: bool = False) -> Entity | None:
        return self.objects.get(entity_id, None)

    async def get_by_ids(
        self, entity_ids: list[GenericUUID], skip_filter: bool = False
    ) -> list[Entity]:
        return [self.objects[entity_id] for entity_id in entity_ids if entity_id in self.objects]

    @overload
    async def get_all(
        self, page: None = None, size: None = None, skip_filter: bool = False
    ) -> list[Entity]: ...

    @overload
    async def get_all(
        self, page: int = 1, size: int = 10, skip_filter: bool = False
    ) -> tuple[int, list[Entity]]: ...

    async def get_all(
        self, page: int | None = None, size: int | None = None, skip_filter: bool = False
    ) -> list[Entity] | tuple[int, list[Entity]]:
        items = list(self.objects.values())
        if page is not None and size is not None:
            start = (page - 1) * size
            end = start + size
            items = items[start:end]
            return items

        return list(items)

    async def add(self, entity: Entity):
        self.objects[entity.id] = entity

    async def persist(self, entity: Entity): ...

    async def persist_all(self): ...

    async def remove(self, entity: Entity):
        del self.objects[entity.id]

    async def restore(self, entity: Entity):
        self.objects[entity.id] = entity
