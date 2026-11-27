"""Provider adapter protocol and registry (ARCHITECTURE AD-6)."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from ..changeset import WriteSpec
from ..content import Skill


@runtime_checkable
class ProviderAdapter(Protocol):
    """Describes a provider's native files and interactive CLI.

    ``AGENTS.md`` is shared and rendered once by the Renderer; adapters
    only add what is provider-specific.
    """

    name: str
    label: str
    executable: str
    login_args: tuple[str, ...]
    status_args: tuple[str, ...]

    def __init__(self, project: Path | None = None) -> None:
        ...

    def instruction_targets(self) -> list[WriteSpec]:
        """Provider-specific instruction files (e.g. Claude's CLAUDE.md)."""
        ...

    def skill_targets(self, skills: list[Skill]) -> list[WriteSpec]:
        """Deploy each canonical SKILL.md into this provider's skills dir."""
        ...

    def has_subscription(self, stdout: str, stderr: str) -> bool:
        """Recognize subscription authentication in native status output."""
        ...


_REGISTRY: dict[str, type] = {}


def register(cls: type) -> type:
    _REGISTRY[cls.name] = cls
    return cls


def get_adapter(name: str, project: Path | None = None) -> ProviderAdapter:
    if name not in _REGISTRY:
        raise KeyError(f"unknown provider: {name} (have {sorted(_REGISTRY)})")
    return _REGISTRY[name](project)


def available_providers() -> list[str]:
    return sorted(_REGISTRY)
