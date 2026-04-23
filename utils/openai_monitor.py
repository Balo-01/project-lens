import httpx
import time
import json
import threading
import collections
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from utils.log_safety import sanitize_log_value
from config.config import LoggerConfig
from utils.logging_setup import get_loggers


@dataclass(frozen=True)
class TelemetryContext:
    conversation_id: str
    session_id: Optional[str] = None
    persona: Optional[str] = None
    mode: Optional[str] = None


LOCAL_TIMEZONE = None
_client_instrumented = False
_monitor_initialized = False
LOG_FILE: Path | None = None
lock = None
trace_lock = None
trace_dict = None

_current_telemetry_context: ContextVar[Optional[TelemetryContext]] | None = None


def _get_module_loggers():
    return get_loggers(LoggerConfig())


def _get_local_timezone():
    global LOCAL_TIMEZONE
    if LOCAL_TIMEZONE is None:
        try:
            LOCAL_TIMEZONE = ZoneInfo("Europe/Bucharest")
        except ZoneInfoNotFoundError:
            LOCAL_TIMEZONE = timezone.utc
    return LOCAL_TIMEZONE


def _get_telemetry_context_var() -> ContextVar[Optional[TelemetryContext]]:
    global _current_telemetry_context
    if _current_telemetry_context is None:
        _current_telemetry_context = ContextVar(
            "current_telemetry_context",
            default=None,
        )
    return _current_telemetry_context


def setup_openai_monitor() -> None:
    global _monitor_initialized, LOG_FILE, lock, trace_lock, trace_dict
    if _monitor_initialized:
        return
    base_dir = Path("logs")
    base_dir.mkdir(parents=True, exist_ok=True)
    LOG_FILE = base_dir / "openai_monitor.log"
    lock = threading.Lock()
    trace_lock = threading.Lock()
    trace_dict = collections.defaultdict(list)
    _monitor_initialized = True


def _ensure_initialized() -> None:
    if not _monitor_initialized:
        raise RuntimeError(
            "openai_monitor is not initialized. Call setup_openai_monitor() from the application entry point first."
        )

def _sanitize_user_fields(record: dict) -> dict:
    safe = dict(record)

    if isinstance(safe.get("message"), str):
        safe["message"] = sanitize_log_value(safe["message"])

    if isinstance(safe.get("error"), str):
        safe["error"] = sanitize_log_value(safe["error"])

    if "payload" in safe:
        safe["payload"] = sanitize_log_value(safe["payload"])

    if isinstance(safe.get("api_calls"), list):
        new_calls = []
        for call in safe["api_calls"]:
            if isinstance(call, dict):
                c = dict(call)
                if isinstance(c.get("error"), str):
                    c["error"] = sanitize_log_value(c["error"])
                new_calls.append(c)
            else:
                new_calls.append(call)
        safe["api_calls"] = new_calls

    return safe


def _write_log(record: dict) -> None:
    _ensure_initialized()
    logging_info, logging_error = _get_module_loggers()
    safe_record = _sanitize_user_fields(record)
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with lock:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(safe_record, ensure_ascii=False) + "\n")
    except Exception as exc:
        logging_error.exception("[openai_monitor] Failed to write telemetry log: %s", exc)


def _get_current_context() -> Optional[TelemetryContext]:
    return _get_telemetry_context_var().get()


def set_telemetry_context(ctx: TelemetryContext):
    _get_telemetry_context_var().set(ctx)


@contextmanager
def bind_telemetry_context(ctx: TelemetryContext):
    token = _get_telemetry_context_var().set(ctx)
    try:
        yield
    finally:
        _get_telemetry_context_var().reset(token)


def _require_context(ctx: Optional[TelemetryContext]) -> TelemetryContext:
    if ctx and ctx.conversation_id:
        return ctx
    raise ValueError("TelemetryContext is required and must include conversation_id.")


def _ctx_from_request(request) -> Optional[TelemetryContext]:
    return request.extensions.get("telemetry_context") or _get_current_context()


def start_conversation(ctx: TelemetryContext):
    _ensure_initialized()
    ctx = _require_context(ctx)
    set_telemetry_context(ctx)
    with trace_lock:
        if ctx.conversation_id not in trace_dict:
            trace_dict[ctx.conversation_id] = []


def log_user_message(ctx: TelemetryContext, message: str):
    _ensure_initialized()
    ctx = _require_context(ctx)
    set_telemetry_context(ctx)

    record = {
        "event_type": "user_message",
        "message_timestamp": datetime.now(timezone.utc).astimezone(_get_local_timezone()).isoformat(),
        "conversation_id": ctx.conversation_id,
        "session_id": ctx.session_id,
        "persona": ctx.persona,
        "mode": ctx.mode,
        "message": message,
        "api_calls": [],
    }
    with trace_lock:
        trace_dict[ctx.conversation_id].append(record)
    _write_log(record)


def log_event(ctx: TelemetryContext, event_name: str, payload: Optional[dict] = None):
    _ensure_initialized()
    ctx = _require_context(ctx)
    set_telemetry_context(ctx)

    record = {
        "event_type": "event",
        "event_timestamp": datetime.now(timezone.utc).astimezone(_get_local_timezone()).isoformat(),
        "conversation_id": ctx.conversation_id,
        "session_id": ctx.session_id,
        "persona": ctx.persona,
        "mode": ctx.mode,
        "event_name": event_name,
        "payload": payload or {},
    }
    with trace_lock:
        trace_dict[ctx.conversation_id].append(record)
    _write_log(record)


def get_trace(conversation_id: str) -> list[dict]:
    _ensure_initialized()
    with trace_lock:
        return list(trace_dict.get(conversation_id, []))


def on_request_start(request):
    _ensure_initialized()
    request.extensions["start_time"] = time.perf_counter()
    ctx = _get_current_context()
    if ctx:
        request.extensions["telemetry_context"] = ctx


def on_request_end(response):
    _ensure_initialized()
    start = response.request.extensions.get("start_time", None)
    duration = time.perf_counter() - start if start else 0.0
    ctx = _ctx_from_request(response.request)

    record = {
        "event_type": "api_call",
        "call_timestamp": datetime.now(timezone.utc).astimezone(_get_local_timezone()).isoformat(),
        "conversation_id": ctx.conversation_id if ctx else None,
        "session_id": ctx.session_id if ctx else None,
        "method": response.request.method,
        "endpoint": response.request.url.path,
        "duration": f"{duration:.2f}s",
        "status_code": response.status_code,
        "error": "",
    }

    if ctx:
        with trace_lock:
            entries = trace_dict.get(ctx.conversation_id, [])
            if entries and "api_calls" in entries[-1]:
                entries[-1]["api_calls"].append(record)
            else:
                trace_dict[ctx.conversation_id].append(
                    {
                        "event_type": "api_call",
                        "call_timestamp": record["call_timestamp"],
                        "conversation_id": record["conversation_id"],
                        "session_id": record["session_id"],
                        "persona": ctx.persona,
                        "mode": ctx.mode,
                        "api_call": record,
                    }
                )


    _write_log(record)


def on_request_error(request, exception):
    _ensure_initialized()
    ctx = _ctx_from_request(request)

    record = {
        "event_type": "api_call",
        "call_timestamp": datetime.now(timezone.utc).astimezone(_get_local_timezone()).isoformat(),
        "conversation_id": ctx.conversation_id if ctx else None,
        "session_id": ctx.session_id if ctx else None,
        "method": request.method,
        "endpoint": request.url.path,
        "duration": "0.00s",
        "status_code": 500,
        "error": str(exception),
    }

    if ctx:
        with trace_lock:
            entries = trace_dict.get(ctx.conversation_id, [])
            if entries and "api_calls" in entries[-1]:
                entries[-1]["api_calls"].append(record)
            else:
                trace_dict[ctx.conversation_id].append(
                    {
                        "event_type": "api_call",
                        "call_timestamp": record["call_timestamp"],
                        "conversation_id": record["conversation_id"],
                        "session_id": record["session_id"],
                        "persona": ctx.persona,
                        "mode": ctx.mode,
                        "api_call": record,
                    }
                )

    _write_log(record)


def instrument_openai_client():
    _ensure_initialized()
    logging_info, _ = _get_module_loggers()
    logging_info.info(
        "[openai_monitor] instrument_openai_client() called - instrumentation is handled by llm_service"
    )


def create_instrumented_http_client():
    _ensure_initialized()
    logging_info, _ = _get_module_loggers()
    logging_info.info(f"[openai_monitor] Logging OpenAI calls to {LOG_FILE}")
    return httpx.Client(
        event_hooks={
            "request": [on_request_start],
            "response": [on_request_end],
        },
        limits=httpx.Limits(max_keepalive_connections=0, max_connections=10),
    )


def on_new_message(
    message: str,
    persona: Optional[str],
    mode: Optional[str],
    conversation_id: Optional[str] = None,
):
    cid = conversation_id or "unknown-conversation"
    log_user_message(
        TelemetryContext(
            conversation_id=cid,
            session_id=cid,
            persona=persona,
            mode=mode,
        ),
        message,
    )

