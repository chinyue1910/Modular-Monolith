from .value_objects import Address, Geolocation, TenantId
from .entities import Plant


class PlantFactory:
    def create(
        self,
        plant_uid: str,
        tenant_id: TenantId,
        name: str,
        country: str | None = None,
        state: str | None = None,
        city: str | None = None,
        address: str | None = None,
        longitude: float | None = None,
        latitude: float | None = None,
    ) -> Plant:
        return Plant(
            plant_uid=plant_uid,
            tenant_id=tenant_id,
            name=name,
            location=Geolocation(longitude=longitude, latitude=latitude),
            address=Address(country=country, state=state, city=city, address=address),
        )
