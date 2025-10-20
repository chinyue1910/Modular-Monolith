import importlib

from fastapi import FastAPI

from ...application.providers import ModuleProvider as BaseModuleProvider
from ...domain.registries import PermissionRegistry
from ...domain.value_objects import Module, ModuleItem


class ModuleProvider(BaseModuleProvider):
    def get_project_modules(self) -> list[Module]:
        return PermissionRegistry.get_all_modules()

    def load_module_items(self, app: FastAPI):
        app.include_router(importlib.import_module("src.api.routers.auth").router)

        module_items: list[ModuleItem] = [
            module_item
            for module in self.get_project_modules()
            for module_item in PermissionRegistry.get_module_items_by_module(module)
        ]

        for module_item in module_items:
            try:
                valid_module_item = importlib.import_module(
                    f"src.api.routers.{module_item.en_name}"
                )
            except Exception:
                pass
            else:
                app.include_router(valid_module_item.router)
