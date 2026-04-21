import re
import time

try:
    from langchain_core.runnables import Runnable
except Exception:  # pragma: no cover
    Runnable = tuple()

from scripts.langgraph.travel_claims_agent.nodes_core.context import error_logger, info_logger


def _is_runnable(obj) -> bool:
    try:
        return isinstance(obj, Runnable)
    except Exception:
        return False


def _supports_invoke(obj) -> bool:
    return callable(getattr(obj, "invoke", None)) or callable(getattr(obj, "ainvoke", None))


class ClaimsAgentToolLogger:
    __claims_logger__ = True

    def __init__(self, tool, tool_name: str, tag: str = "agent-tool"):
        self._tool = tool
        self._tool_name = tool_name
        self._tag = tag

    @staticmethod
    def _safe_repr(val, limit=300):
        try:
            txt = repr(val)
        except Exception as exc:
            txt = f"<unrepresentable: {type(val).__name__}: {exc}>"
        txt = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "***@***", txt)
        txt = re.sub(r"\+?\d[\d\-\s]{6,}\d", "***", txt)
        txt = re.sub(r"(?i)(policy[_\s-]?id\s*[:=]?\s*)(\w+)", r"\1***", txt)
        txt = re.sub(r"(?i)(claim[_\s-]?id\s*[:=]?\s*)(\w+)", r"\1***", txt)
        if len(txt) > limit:
            txt = txt[:limit] + "...(truncated)"
        return txt

    def _log_call(self, method, args, kwargs):
        info_logger.info(
            f"[agent-tool-call] {self._tool_name}.{method} "
            f"args={self._safe_repr(args)} kwargs={self._safe_repr(kwargs)}"
        )

    def _log_return(self, method, result, dur_ms):
        info_logger.info(
            f"[agent-tool-return] {self._tool_name}.{method} "
            f"duration_ms={dur_ms} -> {self._safe_repr(result)}"
        )

    def _log_error(self, method, exc, dur_ms):
        error_logger.error(
            f"[agent-tool-error] {self._tool_name}.{method} "
            f"duration_ms={dur_ms} raised {exc}",
            exc_info=True,
        )

    def invoke(self, *args, **kwargs):
        method = "invoke"
        self._log_call(method, args, kwargs)
        t0 = time.perf_counter()
        try:
            result = self._tool.invoke(*args, **kwargs)
            self._log_return(method, result, int((time.perf_counter() - t0) * 1000))
            return result
        except Exception as exc:
            self._log_error(method, exc, int((time.perf_counter() - t0) * 1000))
            raise

    async def ainvoke(self, *args, **kwargs):
        method = "ainvoke"
        self._log_call(method, args, kwargs)
        t0 = time.perf_counter()
        try:
            result = await self._tool.ainvoke(*args, **kwargs)
            self._log_return(method, result, int((time.perf_counter() - t0) * 1000))
            return result
        except Exception as exc:
            self._log_error(method, exc, int((time.perf_counter() - t0) * 1000))
            raise


def wrap_claims_tool(tool, name: str, tag: str = "agent-tool"):
    if tool is None or getattr(tool, "__claims_logger__", False):
        return tool
    if _supports_invoke(tool):
        return ClaimsAgentToolLogger(tool, name, tag=tag)
    return tool
