"""Experimental interface reserved for a future CAMEL-AI integration."""

from typing import Protocol


class CamelBackend(Protocol):
    def run(self, configuration: dict, scenario: str) -> str:
        """Run a synthetic scenario with the supplied configuration."""
        ...


class CamelAdapter:
    def run(self, configuration: dict, scenario: str) -> str:
        raise NotImplementedError("CAMEL-AI integration is an experimental interface stub")
