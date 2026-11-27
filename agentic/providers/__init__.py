"""Provider adapters (ARCHITECTURE AD-6).

Each adapter isolates one provider's differences; shared rendering lives
in :mod:`agentic.render`. Adapters are intentionally thin — both Claude
Code and Codex read ``AGENTS.md`` natively and discover ``SKILL.md`` the
same way, so the only real differences are target directories and the
Claude ``CLAUDE.md`` import file.
"""

from .base import ProviderAdapter, get_adapter, available_providers
from .claude_code import ClaudeCodeAdapter
from .codex import CodexAdapter

__all__ = [
    "ProviderAdapter",
    "get_adapter",
    "available_providers",
    "ClaudeCodeAdapter",
    "CodexAdapter",
]
