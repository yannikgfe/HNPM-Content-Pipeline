"""Discovering agents by name.

Agents are found by scanning the `Code.Agents` package for subpackages that
contain an `agent` module. Adding an agent means adding a directory — never
editing a list here.
"""

from __future__ import annotations

import importlib
import importlib.util
import pkgutil
from types import ModuleType

from .errors import ConfigError

_PACKAGE = "Code.Agents"


def available() -> list[str]:
    """Names of all importable agents, sorted."""
    package = importlib.import_module(_PACKAGE)
    names = []
    for info in pkgutil.iter_modules(package.__path__):
        if not info.ispkg:
            continue
        if importlib.util.find_spec(f"{_PACKAGE}.{info.name}.agent") is not None:
            names.append(info.name)
    return sorted(names)


def load(name: str) -> ModuleType:
    """Import one agent's `agent` module by name."""
    if name not in available():
        raise ConfigError(
            f"Unknown agent '{name}'. Available: {', '.join(available()) or 'none'}"
        )
    return importlib.import_module(f"{_PACKAGE}.{name}.agent")


def summary(name: str) -> str:
    return getattr(load(name), "SUMMARY", "")
