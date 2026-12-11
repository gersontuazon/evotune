"""Experimental interface reserved for a future OASIS integration."""

from typing import Protocol


class OasisBackend(Protocol):
    def run(self, configuration: dict, scenario: str) -> str:
        """Run a synthetic scenario with the supplied configuration."""
        ...


class OasisAdapter:
    def run(self, configuration: dict, scenario: str) -> str:
        raise NotImplementedError("OASIS integration is an experimental interface stub")
