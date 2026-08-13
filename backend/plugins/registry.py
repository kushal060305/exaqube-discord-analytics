from __future__ import annotations
import importlib
import pkgutil
from backend.plugins.base import Plugin


class PluginRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, type[Plugin]] = {}

    def discover(self) -> None:
        import backend.plugins as package
        for module in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
            if module.name.endswith(".plugin"):
                imported = importlib.import_module(module.name)
                candidate = getattr(imported, "PLUGIN", None)
                if isinstance(candidate, type) and issubclass(candidate, Plugin):
                    self._plugins[candidate.name] = candidate

    def get(self, name: str) -> type[Plugin]:
        return self._plugins[name]

    def definitions(self) -> list[dict]:
        return [plugin.tool_definition() for plugin in self._plugins.values()]

    @property
    def names(self) -> set[str]:
        return set(self._plugins)


registry = PluginRegistry()
