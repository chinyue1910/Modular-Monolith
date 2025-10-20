from abc import ABC, abstractmethod
from typing import Any

from ...domain.value_objects import Module


class ModuleProvider(ABC):
    @abstractmethod
    def get_project_modules(self) -> list[Module]:
        raise NotImplementedError()

    @abstractmethod
    def load_module_items(self, app: Any):
        raise NotImplementedError()

    def check_module_enabled(self, module_en_name: str) -> bool:
        modules = self.get_project_modules()
        return any(module.en_name == module_en_name for module in modules)
