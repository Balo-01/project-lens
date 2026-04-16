from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env_flag(name: str, default: bool = False) -> bool:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class CopilotSdkConfig:
    repo_root: Path
    github_root: Path
    default_model: str
    streaming: bool
    allow_shell: bool
    allow_write: bool
    allow_url: bool
    allow_mcp: bool

    @classmethod
    def from_env(cls, repo_root: Path | None = None) -> "CopilotSdkConfig":
        resolved_repo_root = repo_root or Path(__file__).resolve().parent.parent
        return cls(
            repo_root=resolved_repo_root,
            github_root=resolved_repo_root / ".github",
            default_model=os.getenv("COPILOT_SDK_MODEL", "gpt-4.1"),
            streaming=_env_flag("COPILOT_SDK_STREAMING", True),
            allow_shell=_env_flag("COPILOT_SDK_ALLOW_SHELL", False),
            allow_write=_env_flag("COPILOT_SDK_ALLOW_WRITE", False),
            allow_url=_env_flag("COPILOT_SDK_ALLOW_URL", False),
            allow_mcp=_env_flag("COPILOT_SDK_ALLOW_MCP", False),
        )
