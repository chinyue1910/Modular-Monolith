from dataclasses import dataclass, field

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..events import ScadaCreatedEvent
from ..value_objects import UiRoute
from .creator import Creator


@dataclass(kw_only=True)
class Scada(AggregateRoot):
    name: str = field(metadata={"description": "Name of the SCADA system"})
    active: bool = field(metadata={"description": "Is the SCADA system active"})
    json_setting: str | None = field(
        default=None, metadata={"description": "JSON configuration settings for the SCADA system"}
    )
    route: UiRoute = field(metadata={"description": "UI route information for the SCADA system"})
    plant_id: GenericUUID = field(metadata={"description": "ID of the associated plant"})
    creator: Creator | None = field(
        default=None, repr=False, metadata={"description": "Creator information"}
    )
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "Timestamp metadata"}
    )

    def rename(self, new_name: str) -> None:
        self.name = new_name

    def activate(self) -> None:
        self.active = True

    def deactivate(self) -> None:
        self.active = False

    def update_route(self, page: str, path: str) -> None:
        self.route = UiRoute(page=page, path=path)

    def update_json_setting(self, json_setting: str | None = None) -> None:
        self.json_setting = json_setting

    @staticmethod
    def create(
        name: str,
        plant_id: GenericUUID,
        page: str,
        path: str,
        active: bool = True,
    ) -> "Scada":
        scada = Scada(
            name=name, route=UiRoute(page=page, path=path), plant_id=plant_id, active=active
        )
        scada.register_event(
            ScadaCreatedEvent(
                aggregate_id=scada.id,
                aggregate_type=scada.__class__.__name__,
                event_type=ScadaCreatedEvent.__name__,
            )
        )
        return scada
