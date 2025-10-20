from dataclasses import asdict, dataclass, field
from datetime import datetime
from ipaddress import IPv4Address

from src.modules.shared.domain.registries import DocumentRegistry
from src.modules.shared.domain.value_objects import Document, DocumentType, ScadaPermission
from src.seedwork.domain.entities import AggregateRoot, Entity
from src.seedwork.domain.value_objects import GenericUUID

from .events import UserCreatedEvent
from .value_objects import AlarmLevel, ScadaAccessPermission


@dataclass(kw_only=True)
class Plant(Entity):
    name: str | None = None


@dataclass(kw_only=True)
class Scada(Entity):
    name: str | None = None
    local: ScadaPermission
    remote: ScadaPermission


@dataclass(kw_only=True)
class Role(AggregateRoot):
    name: str
    active: bool
    created_by_id: GenericUUID | None = None
    module_item_permission_names: list[str] = field(default_factory=list, repr=False)
    plants: list[Plant] = field(default_factory=list, repr=False)
    documents: list[Document] = field(default_factory=list, repr=False)
    scadas: list[Scada] = field(default_factory=list, repr=False)

    @staticmethod
    def create(
        name: str,
        active: bool,
        permissions: list[str],
        plant_ids: list[GenericUUID],
        document_types: list[DocumentType],
        scadas: list[ScadaAccessPermission],
    ) -> "Role":
        return Role(
            id=GenericUUID.next_id(),
            name=name,
            active=active,
            module_item_permission_names=permissions,
            plants=[Plant(id=plant_id) for plant_id in plant_ids],
            documents=[
                doc
                for document_type in document_types
                if (doc := DocumentRegistry.get_by_type(document_type)) is not None
            ],
            scadas=[Scada(**asdict(scada)) for scada in scadas],
        )


@dataclass(kw_only=True)
class User(AggregateRoot):
    account: str
    password: str
    name: str
    ip: IPv4Address | None = None
    email: str
    two_factor: str
    tenant_id: GenericUUID
    verified_at: datetime | None = None
    alarm_level: AlarmLevel | None = None
    created_by_id: GenericUUID | None = None
    role_ids: list[GenericUUID] = field(default_factory=list, repr=False)
    created_role_ids: list[GenericUUID] = field(default_factory=list, repr=False)

    @property
    def is_verified(self) -> bool:
        return self.verified_at is not None

    @property
    def first_login(self) -> bool:
        return self.ip is None

    @property
    def is_root(self) -> bool:
        return self.created_by_id is None

    def change_password(self, new_hashed_password: str):
        self.password = new_hashed_password

    @staticmethod
    def create(
        account: str,
        name: str,
        email: str,
        two_factor: str,
        password: str,
        tenant_id: GenericUUID,
        role_ids: list[GenericUUID] | None = None,
    ) -> "User":
        user = User(
            id=GenericUUID.next_id(),
            account=account,
            name=name,
            email=email,
            two_factor=two_factor,
            password=password,
            tenant_id=tenant_id,
            role_ids=role_ids or [],
        )
        user.register_event(UserCreatedEvent(email=user.email, two_factor=user.two_factor))
        return user
