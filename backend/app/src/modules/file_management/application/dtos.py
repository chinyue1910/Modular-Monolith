from dataclasses import dataclass
from src.modules.shared.domain.value_objects import Document


@dataclass(kw_only=True)
class DocumentDto(Document): ...
