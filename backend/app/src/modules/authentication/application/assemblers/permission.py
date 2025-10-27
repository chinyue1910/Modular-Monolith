from src.seedwork.domain.value_objects import Permission

from ..dtos import PermissionDto


class PermissionAssembler:
    async def to_dto(self, permission: Permission) -> PermissionDto:
        return PermissionDto(
            operation_en_name=permission.en_name,
            operation_zh_name=permission.zh_name,
            module_item_en_name=permission.module_item.en_name,
            module_item_zh_name=permission.module_item.zh_name,
            module_en_name=permission.module_item.module.en_name,
            module_zh_name=permission.module_item.module.zh_name,
        )
