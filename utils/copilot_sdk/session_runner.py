from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

from config.copilot_sdk import CopilotSdkConfig

from .agent_factory import build_custom_agent_blueprints
from .registry import build_registry
from .router import compose_task_brief, route_task
from .tools import build_custom_tools


def _sdk_imports() -> tuple[Any, Any]:
    try:
        from copilot import CopilotClient  # type: ignore
        from copilot.session import PermissionRequestResult  # type: ignore
    except ImportError as exc:  # noqa: PERF203 - narrow import guard for optional runtime dependency
        raise RuntimeError(
            "github-copilot-sdk is not installed in the active environment. "
            "Install dependencies from requirements.txt before running the Copilot SDK session runner."
        ) from exc

    return CopilotClient, PermissionRequestResult


def build_permission_handler(config: CopilotSdkConfig) -> Callable[[Any, dict[str, Any]], Any]:
    _, PermissionRequestResult = _sdk_imports()

    def on_permission_request(request: Any, invocation: dict[str, Any]) -> Any:
        del invocation
        kind = getattr(getattr(request, "kind", None), "value", getattr(request, "kind", ""))

        if kind == "shell" and not config.allow_shell:
            return PermissionRequestResult(kind="denied-interactively-by-user")
        if kind == "write" and not config.allow_write:
            return PermissionRequestResult(kind="denied-interactively-by-user")
        if kind == "url" and not config.allow_url:
            return PermissionRequestResult(kind="denied-interactively-by-user")
        if kind == "mcp" and not config.allow_mcp:
            return PermissionRequestResult(kind="denied-interactively-by-user")

        return PermissionRequestResult(kind="approved")

    return on_permission_request


async def run_copilot_task(
    task: str,
    *,
    model: str | None = None,
    preferred_agent: str | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    config = CopilotSdkConfig.from_env(repo_root)
    registry = build_registry(config.repo_root)
    decision = route_task(task, registry)
    prompt = compose_task_brief(decision, registry)
    blueprints = build_custom_agent_blueprints(registry)
    custom_agents = [blueprint.model_dump(exclude_none=True) for blueprint in blueprints]

    CopilotClient, _ = _sdk_imports()
    done = asyncio.Event()
    messages: list[str] = []
    events: list[str] = []

    def on_event(event: Any) -> None:
        event_type = getattr(getattr(event, "type", None), "value", getattr(event, "type", ""))
        events.append(str(event_type))

        if event_type == "assistant.message":
            content = getattr(getattr(event, "data", None), "content", None)
            if content:
                messages.append(str(content))
        elif event_type == "session.idle":
            done.set()

    async with CopilotClient() as client:
        async with await client.create_session(
            model=model or config.default_model,
            streaming=config.streaming,
            custom_agents=custom_agents,
            agent=preferred_agent or decision.preferred_agent_id,
            on_permission_request=build_permission_handler(config),
            tools=build_custom_tools(config.repo_root),
            working_directory=str(config.repo_root),
            on_event=on_event,
        ) as session:
            await session.send(prompt)
            await done.wait()

    return {
        "decision": decision.model_dump(mode="json"),
        "event_types": events,
        "messages": messages,
    }
