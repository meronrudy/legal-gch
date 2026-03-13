"""
Base plugin system for the FastAPI skeleton.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict

class Plugin(ABC):
    """Abstract base class for plugins."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Plugin name."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Plugin description."""
        pass

    @abstractmethod
    def process(self, data: str) -> str:
        """Process the input data and return result."""
        pass

    def validate_input(self, data: str) -> bool:
        """Validate input data. Default implementation accepts any string."""
        return isinstance(data, str) and len(data) > 0

    def get_metadata(self) -> Dict[str, Any]:
        """Get plugin metadata."""
        return {
            "name": self.name,
            "description": self.description,
            "version": getattr(self, "version", "1.0.0")
        }

class ContractsPlugin(Plugin):
    """Contracts analysis plugin."""

    @property
    def name(self) -> str:
        return "contracts"

    @property
    def description(self) -> str:
        return "Analyzes contract data"

    def process(self, data: str) -> str:
        if not self.validate_input(data):
            return "Invalid contract data"
        return f"Analyzing contract: {data}"

class ESGPlugin(Plugin):
    """ESG evaluation plugin."""

    @property
    def name(self) -> str:
        return "esg"

    @property
    def description(self) -> str:
        return "Evaluates environmental, social, governance data"

    def process(self, data: str) -> str:
        if not self.validate_input(data):
            return "Invalid ESG data"
        return f"Evaluating ESG: {data}"

# Plugin instances
contracts_plugin = ContractsPlugin()
esg_plugin = ESGPlugin()

# Plugin registry
available_plugins = {
    contracts_plugin.name: contracts_plugin,
    esg_plugin.name: esg_plugin
}