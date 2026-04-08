import collections
import json
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo
import httpx
import openai
from config.config import LoggerConfig
from utils.logging_setup import get_loggers


@dataclass(frozen=True)
class TelemetryContext:
    conversation_id: str
    session_id: Optional[str] = None
    persona: Optional[str] = None
    mode: Optional[str] = None


romania_tz = ZoneInfo("Europe/Bucharest")
_client_instrumented = False

base_dir = Path("logs")
base_dir.mkdir(parents=True, exist_ok=True)
LOG_FILE = base_dir / "openai_monitor.log"

lock = threading.Lock()
trace_dict = collections.defaultdict(list)
trace_lock = threading.Lock()

logging_info, logging_error = get_loggers(LoggerConfig())

_current_telemetry_context: ContextVar[Optional[TelemetryContext]] = ContextVar(
    "current_telemetry_context",
    default=None,
)


def _write_log(record: dict):
    with lock:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")


def _get_current_context() -> Optional[TelemetryContext]:
    return _current_telemetry_context.get()


def set_telemetry_context(ctx: TelemetryContext):
    _current_telemetry_context.set(ctx)


@contextmanager
def bind_telemetry_context(ctx: TelemetryContext):
    token = _current_telemetry_context.set(ctx)
    try:
        yield
    finally:
        _current_telemetry_context.reset(token)


def _get_conversation_id_from_request(request) -> str:
    ctx = request.extensions.get("telemetry_context") or _get_current_context()
    if ctx and ctx.conversation_id:
        return ctx.conversation_id
    return "unknown-conversation"


def on_request_start(request):
    request.extensions["start_time"] = time.perf_counter()
    ctx = _get_current_context()
    if ctx:
        request.extensions["telemetry_context"] = ctx


def on_request_end(response):
    start = response.request.extensions.get("start_time", None)
    duration = time.perf_counter() - start if start else 0.0
    record = {
        "call_timestamp": datetime.now(timezone.utc).astimezone(romania_tz).isoformat(),
        "method": response.request.method,
        "endpoint": response.request.url.path,
        "duration": f"{duration:.2f}s",
        "status_code": response.status_code,
        "error": "",
    }

    conversation_id = _get_conversation_id_from_request(response.request)
    with trace_lock:
        if trace_dict[conversation_id]:
            trace_dict[conversation_id][-1]["api_calls"].append(record)
        logging_info.info(f"[TRACE DICT]: {json.dumps(trace_dict)}")
    _write_log(record)


def on_request_error(request, exception):
    record = {
        "call_timestamp": datetime.now(timezone.utc).astimezone(romania_tz).isoformat(),
        "method": request.method,
        "endpoint": request.url.path,
        "duration": "0.00s",
        "status_code": 500,
        "error": str(exception),
    }

    conversation_id = _get_conversation_id_from_request(request)
    with trace_lock:
        if trace_dict[conversation_id]:
            trace_dict[conversation_id][-1]["api_calls"].append(record)
    _write_log(record)


def _on_new_message_ctx(ctx: TelemetryContext, message: str):
    set_telemetry_context(ctx)
    record = {
        "message_timestamp": datetime.now(timezone.utc).astimezone(romania_tz).isoformat(),
        "persona": ctx.persona,
        "mode": ctx.mode,
        "message": message,
        "api_calls": [],
    }
    with trace_lock:
        trace_dict[ctx.conversation_id].append(record)
        logging_info.info(f"[TRACE DICT]: {json.dumps(trace_dict)}")
    _write_log(record)


def on_new_message(
    message: str,
    persona: Optional[str],
    mode: Optional[str],
    conversation_id: Optional[str] = None,
):
    cid = conversation_id or "unknown-conversation"
    ctx = TelemetryContext(
        conversation_id=cid,
        session_id=cid,
        persona=persona,
        mode=mode,
    )
    _on_new_message_ctx(ctx, message)


def _on_new_conversation_ctx(ctx: TelemetryContext):
    set_telemetry_context(ctx)
    with trace_lock:
        if ctx.conversation_id not in trace_dict:
            trace_dict[ctx.conversation_id] = []


def on_new_conversation(conversation_id: str):
    ctx = TelemetryContext(conversation_id=conversation_id)
    _on_new_conversation_ctx(ctx)


def instrument_openai_client():
    global _client_instrumented

    if _client_instrumented:
        logging_info.info("[openai_monitor] Client already instrumented - skipping re-init.")
        return

    instrumented_client = httpx.Client(
        event_hooks={
            "request": [on_request_start],
            "response": [on_request_end],
            "exception": [on_request_error],
        },
        limits=httpx.Limits(max_keepalive_connections=0, max_connections=10),
    )

    original_init = openai.OpenAI.__init__

    def patched_init(self, *args, **kwargs):
        kwargs["http_client"] = instrumented_client
        original_init(self, *args, **kwargs)

    openai.OpenAI.__init__ = patched_init
    _client_instrumented = True

    logging_info.info(f"[openai_monitor] Logging OpenAI calls to {LOG_FILE}")
