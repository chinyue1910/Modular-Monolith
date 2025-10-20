from dataclasses import asdict

from src.seedwork.domain.value_objects import GenericUUID
from src.modules.shared.domain.registries import DocumentRegistry
from src.modules.shared.domain.value_objects import (
    DocumentType,
    PermissionName
)

from ..application.providers import PasswordProvider
from .entities import Plant, Role, Scada, User
from .value_objects import ScadaAccessPermission


class UserFactory:
    def __init__(self, password_provider: PasswordProvider):
        self.password_provider = password_provider

    def create(
        self,
        account: str,
        name: str,
        email: str,
        password: str,
        tenant_id: GenericUUID,
        role_ids: list[GenericUUID] | None = None,
    ) -> User:
        return User(
            account=account,
            name=name,
            email=email,
            password=self.password_provider.hash_password(password),
            tenant_id=tenant_id,
            role_ids=role_ids,
        )


class RoleFactory:
    def create(
        self,
        name: str,
        active: bool,
        permissions: list[str],
        plants: list[GenericUUID],
        documents: list[DocumentType],
        scadas: list[ScadaAccessPermission],
    ) -> Role:
        return Role(
            name=name,
            active=active,
            module_item_permission_names=[PermissionName(permission) for permission in permissions],
            plants=[Plant(plant_id=plant) for plant in plants],
            documents=[DocumentRegistry.get_by_type(document) for document in documents],
            scadas=[Scada(**asdict(scada)) for scada in scadas],
        )
