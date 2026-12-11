"""Engine registry: get_engine(name) for prompt, agent, model, flow, swarm."""
from __future__ import annotations

import importlib
from typing import Optional

_ENGINES = {
    "prompt": ("evotune.engines.evo_prompt", "PromptEngine"),
    "agent": ("evotune.engines.evo_agent", "AgentEngine"),
    "model": ("evotune.engines.evo_model", "ModelEngine"),
    "flow": ("evotune.engines.evo_flow", "FlowEngine"),
    "swarm": ("evotune.engines.evo_swarm", "SwarmEngine"),
}


def available_engines() -> list[dict]:
    out = []
    for name in _ENGINES:
        cls = _load(name)
        out.append({"name": name, "description": cls.description, "experimental": cls.experimental})
    return out


def _load(name: str):
    if name not in _ENGINES:
        raise KeyError(f"unknown engine {name!r}; available: {sorted(_ENGINES)}")
    mod, cls = _ENGINES[name]
    return getattr(importlib.import_module(mod), cls)


def get_engine(name: str, exp=None):
    from evotune.core.config import ExperimentConfig
    cls = _load(name)
    return cls(exp or ExperimentConfig(engine=name))
