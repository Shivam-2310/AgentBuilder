"""Plugin registry — discovers and manages agent type plugins at runtime."""

import importlib
import logging
import pkgutil
from pathlib import Path

from app.plugins.base import AgentPlugin

logger = logging.getLogger(__name__)


class PluginNotFoundError(Exception):
    """Raised when a requested plugin is not found."""


class PluginRegistry:
    """Singleton registry that discovers and manages agent type plugins.

    Plugins are discovered automatically at startup by scanning the
    app/plugins/ directory. Each plugin is a sub-package containing
    a 'plugin.py' module with a class that extends AgentPlugin.
    """

    _plugins: dict[str, AgentPlugin] = {}
    _discovered: bool = False

    @classmethod
    def register(cls, plugin: AgentPlugin) -> None:
        """Register a plugin instance."""
        if plugin.plugin_id in cls._plugins:
            logger.warning(
                "Plugin '%s' already registered — overwriting", plugin.plugin_id
            )
        cls._plugins[plugin.plugin_id] = plugin
        logger.info(
            "Registered plugin: %s (v%s) — %s",
            plugin.plugin_id,
            plugin.version,
            plugin.display_name,
        )

    @classmethod
    def get(cls, plugin_id: str) -> AgentPlugin:
        """Get a plugin by its ID. Raises PluginNotFoundError if missing."""
        if not cls._discovered:
            cls.discover()

        if plugin_id not in cls._plugins:
            raise PluginNotFoundError(
                f"No plugin registered for '{plugin_id}'. "
                f"Available plugins: {list(cls._plugins.keys())}"
            )
        return cls._plugins[plugin_id]

    @classmethod
    def list_all(cls) -> list[dict]:
        """List all registered plugins with their metadata."""
        if not cls._discovered:
            cls.discover()

        return [
            {
                "plugin_id": p.plugin_id,
                "display_name": p.display_name,
                "description": p.description,
                "version": p.version,
                "icon": p.icon,
                "accepted_file_types": p.accepted_file_types,
            }
            for p in cls._plugins.values()
        ]

    @classmethod
    def discover(cls) -> None:
        """Auto-discover and register all plugins.

        Scans the app/plugins/ directory for sub-packages that contain
        a 'plugin.py' module with an AgentPlugin subclass. The subclass
        is instantiated and registered automatically.
        """
        if cls._discovered:
            return

        plugins_dir = Path(__file__).parent

        # Find all sub-packages (directories with __init__.py)
        for finder, name, is_pkg in pkgutil.iter_modules(
            [str(plugins_dir)]
        ):
            if not is_pkg or name.startswith("_"):
                continue

            # Skip the base module itself
            if name == "base":
                continue

            try:
                module = importlib.import_module(f"app.plugins.{name}.plugin")

                # Find all AgentPlugin subclasses in the module
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if (
                        isinstance(attr, type)
                        and issubclass(attr, AgentPlugin)
                        and attr is not AgentPlugin
                    ):
                        plugin_instance = attr()
                        cls.register(plugin_instance)
                        break  # One plugin class per module
                else:
                    logger.warning(
                        "No AgentPlugin subclass found in app.plugins.%s.plugin",
                        name,
                    )

            except Exception as e:
                logger.error(
                    "Failed to load plugin '%s': %s", name, e, exc_info=True
                )

        cls._discovered = True
        logger.info("Plugin discovery complete: %d plugins found", len(cls._plugins))

    @classmethod
    def reset(cls) -> None:
        """Reset the registry (useful for testing)."""
        cls._plugins.clear()
        cls._discovered = False
