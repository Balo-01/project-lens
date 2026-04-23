from __future__ import annotations

from typing import Any

from config.config import LoggerConfig
from utils.logging_setup import get_loggers


def _get_module_loggers():
    return get_loggers(LoggerConfig())


class LoggedTool:
    """Thin wrapper that logs sync tool invocations via info_logger."""

    def __init__(self, tool: Any, name: str):
        self._tool = tool
        self._name = name

    def __getattr__(self, item: str):
        return getattr(self._tool, item)

    def invoke(self, *args, **kwargs):
        info_logger, error_logger = _get_module_loggers()
        info_logger.info(
            "[agent-tool-call] %s args=%s kwargs=%s",
            self._name,
            _format_tool_value(args),
            _format_tool_value(kwargs),
        )
        try:
            result = self._tool.invoke(*args, **kwargs)
        except Exception as exc:  # pragma: no cover
            info_logger.exception("[agent-tool-error] %s raised %s", self._name, exc)
            raise
        info_logger.info(
            "[agent-tool-return] %s -> %s",
            self._name,
            _format_tool_value(result),
        )
        return result


def _format_tool_value(value: Any, limit: int = 400) -> str:
    try:
        text = repr(value)
    except Exception as exc:  # pragma: no cover
        text = f"<unrepr {type(value).__name__}: {exc}>"
    if len(text) > limit:
        text = text[:limit] + " ...(truncated)"
    return text


def wrap_tool(tool: Any, name: str):
    invoke_fn = getattr(tool, "invoke", None)
    if callable(invoke_fn):
        return LoggedTool(tool, name)
    return tool
