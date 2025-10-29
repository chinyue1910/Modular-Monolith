from dataclasses import dataclass, field

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID
from datetime import datetime
from .value_object import Credentials


@dataclass
class Plant(AggregateRoot):
    name: str


@dataclass
class LineBot(AggregateRoot):
    credentials: Credentials
    verified_at: datetime | None = None
    created_by_id: GenericUUID | None = None
    creator: str | None = None
    plant_ids: list[GenericUUID] = field(default_factory=list)

    def verify(self):
        self.verified_at = datetime.now()

    def update_credentials(
        self,
        channel_id: str,
        channel_name: str,
        channel_secret: str,
        channel_access_token: str,
    ):
        self.credentials = Credentials(
            channel_id=channel_id,
            channel_name=channel_name,
            channel_secret=channel_secret,
            channel_access_token=channel_access_token,
        )

    def sync_plants(self, plant_ids: list[GenericUUID]):
        self.plant_ids = plant_ids

    @staticmethod
    def create(
        channel_id: str,
        channel_name: str,
        channel_secret: str,
        channel_access_token: str,
        verified_at: datetime | None = None,
    ) -> "LineBot":
        return LineBot(
            id=GenericUUID.next_id(),
            credentials=Credentials(
                channel_id=channel_id,
                channel_name=channel_name,
                channel_secret=channel_secret,
                channel_access_token=channel_access_token,
            ),
            verified_at=verified_at,
        )
