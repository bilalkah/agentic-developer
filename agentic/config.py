"""Project configuration (ARCHITECTURE AD-5).

`.agentic/config.toml` is read-only to the toolkit via stdlib
``tomllib``; `init` scaffolds a commented template once and never
rewrites it (the developer owns it). Writing a TOML *serialiser* is
avoided — we template on creation and read thereafter.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_NAME = "config.toml"
DEFAULT_PROFILE = "generic"
AUTO_PROFILE = "auto"
DEFAULT_PROVIDERS = ("claude_code", "codex")


class ConfigError(Exception):
    pass


@dataclass
class ProjectConfig:
    profile: str = DEFAULT_PROFILE
    providers: list[str] = field(default_factory=lambda: list(DEFAULT_PROVIDERS))
    collaboration_enabled: bool = False
    checks: list[dict] = field(default_factory=list)
    sync_live: bool = True  # on unless the project explicitly opts out

    @classmethod
    def load(cls, path: Path) -> "ProjectConfig":
        if not path.exists():
            raise ConfigError(f"config not found: {path}")
        data = tomllib.loads(path.read_text("utf-8"))
        profile = data.get("profile", DEFAULT_PROFILE)
        providers = data.get("providers", list(DEFAULT_PROVIDERS))
        if not isinstance(profile, str):
            raise ConfigError("'profile' must be a string")
        if not isinstance(providers, list) or not all(
            isinstance(p, str) for p in providers
        ):
            raise ConfigError("'providers' must be a list of strings")
        if not providers:
            raise ConfigError("'providers' must not be empty")
        collab = data.get("collaboration", {})
        checks = data.get("checks", [])
        sync = data.get("sync", {})
        if not isinstance(collab, dict) or not isinstance(checks, list):
            raise ConfigError("'collaboration' must be a table and 'checks' must be an array")
        if not isinstance(sync, dict):
            raise ConfigError("'sync' must be a table")
        return cls(
            profile=profile,
            providers=providers,
            collaboration_enabled=bool(collab.get("enabled", False)),
            checks=checks,
            # Live sync is on by default. A project opts out only by
            # setting live = false explicitly; an absent key adopts the
            # default, so existing projects pick it up automatically.
            sync_live=bool(sync.get("live", True)),
        )


def default_template(
    profile: str = DEFAULT_PROFILE, providers: tuple[str, ...] = DEFAULT_PROVIDERS
) -> str:
    providers_toml = ", ".join(f'"{p}"' for p in providers)
    return (
        "# Agentic Developer — project configuration.\n"
        "# Start to sync provider files. Use auto to detect the profile.\n\n"
        f'profile = "{profile}"\n'
        f"providers = [{providers_toml}]\n\n"
        "# Reserved for future cross-provider collaboration support.\n"
        "[collaboration]\n"
        "enabled = false\n\n"
        "# Live sync keeps provider files current during an active session\n"
        "# and is ON by default: `agentic start`/`update` install a Claude\n"
        "# Code UserPromptSubmit hook that runs `agentic sync` between turns.\n"
        "# Codex syncs at start and on resume. No session is ever restarted\n"
        "# automatically. To opt out, uncomment the line below.\n"
        "[sync]\n"
        "# live = false\n\n"
        "# Verification checks run by `agentic verify` (no AI). Edit these\n"
        "# to match your project. A missing tool or timeout is reported,\n"
        "# never a pass. Set optional = true for checks that may be absent.\n"
        "#\n"
        '# [[checks]]\n'
        '# name = "tests"\n'
        '# command = "pytest -q"\n'
        '# timeout = 600\n'
        "#\n"
        '# [[checks]]\n'
        '# name = "lint"\n'
        '# command = "ruff check ."\n'
        '# optional = true\n'
    )
