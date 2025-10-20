from src.seedwork.domain.value_objects import GenericUUID
from dataclasses import dataclass


@dataclass(frozen=True)
class ScadaId(GenericUUID): ...


@dataclass(frozen=True)
class PlantId(GenericUUID): ...


@dataclass(frozen=True)
class UserId(GenericUUID): ...
