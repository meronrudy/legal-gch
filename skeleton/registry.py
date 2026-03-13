"""
Plugin registry for dynamic loading and management of plugins.
"""

import importlib
import os
from typing import Dict, Callable, Any

class PluginRegistry:
    """Registry for managing plugins dynamically."""

    def __init__(self):
        self._plugins: Dict[str, Callable[[str], str]] = {}

    def register_plugin(self, name: str, plugin_func: Callable[[str], str]) -> None:
        """Register a plugin function."""
        self._plugins[name] = plugin_func

    def unregister_plugin(self, name: str) -> None:
        """Unregister a plugin."""
        self._plugins.pop(name, None)

    def get_plugin(self, name: str) -> Callable[[str], str]:
        """Get a plugin by name."""
        return self._plugins.get(name)

    def list_plugins(self) -> list[str]:
        """List all registered plugin names."""
        return list(self._plugins.keys())

    def execute_plugin(self, name: str, data: str) -> str:
        """Execute a plugin with data."""
        plugin = self.get_plugin(name)
        if not plugin:
            raise ValueError(f"Plugin '{name}' not found")
        return plugin(data)

    def load_plugins_from_directory(self, directory: str) -> None:
        """Dynamically load plugins from a directory."""
        if not os.path.exists(directory):
            return

        for filename in os.listdir(directory):
            if filename.endswith('.py') and not filename.startswith('__'):
                module_name = filename[:-3]  # Remove .py
                try:
                    module = importlib.import_module(f'plugins.{module_name}')
                    if hasattr(module, 'process'):
                        self.register_plugin(module_name, module.process)
                except ImportError:
                    pass  # Skip if can't import

# Global registry instance
registry = PluginRegistry()