import httpx
import openai
import time
import json
import threading
import collections
import streamlit as st
from zoneinfo import ZoneInfo
from datetime import datetime, timezone
from pathlib import Path
from utils.logging_setup import get_loggers
from config.config import LoggerConfig
from config.paths import LOGS_DIR


romania_tz = ZoneInfo("Europe/Bucharest")
_client_instrumented = False



LOGS_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOGS_DIR / "openai_monitor.log"


lock = threading.Lock()
trace_dict = collections.defaultdict(list)
trace_lock = threading.Lock()


logging_info, logging_error = get_loggers(LoggerConfig())


def _write_log(record: dict) -> None:
    with lock:
        with open(LOG_FILE, "a") as f:
            f.write(json.dumps(record) + "\n")


def on_request_start(request) -> None:
    request.extensions["start_time"] = time.perf_counter()


def on_request_end(response) -> None:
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
    with trace_lock:
        if trace_dict[st.session_state.session_id]:
            trace_dict[st.session_state.session_id][-1]["api_calls"].append(record)
        logging_info.info(f"[TRACE DICT]: {json.dumps(trace_dict)}")
    _write_log(record)


def on_request_error(request, exception) -> None:
    record = {
        "call_timestamp": datetime.now(timezone.utc).astimezone(romania_tz).isoformat(),
        "method": request.method,
        "endpoint": request.url.path,
        "duration": "0.00s",
        "status_code": 500,
        "error": str(exception),
    }
    with trace_lock:
        if trace_dict[st.session_state.session_id]:
            trace_dict[st.session_state.session_id][-1]["api_calls"].append(record)
    _write_log(record)

def on_new_message(message, persona, mode) -> None:
    record = {
        "message_timestamp": datetime.now(timezone.utc).astimezone(romania_tz).isoformat(),
        "persona": persona,
        "mode": mode,
        "message": message,
        "api_calls": []
    }
    with trace_lock:
        trace_dict[st.session_state.session_id].append(record)
        logging_info.info(f"[TRACE DICT]: {json.dumps(trace_dict)}")
    _write_log(record)

def on_new_conversation(conversation_id) -> None:
    with trace_lock:
        if conversation_id not in trace_dict:
            trace_dict[conversation_id] = []

def instrument_openai_client() -> None:
    global _client_instrumented

    if _client_instrumented:
        logging_info.info("[openai_monitor] Client already instrumented — skipping re-init.")
        return

    instrumented_client = httpx.Client(
        event_hooks={
            "request": [on_request_start],
            "response": [on_request_end],
            "exception": [on_request_error],
        },
        limits=httpx.Limits(max_keepalive_connections=0, max_connections=10)
    )

    original_init = openai.OpenAI.__init__

    def patched_init(self, *args, **kwargs) -> None:
        kwargs['http_client'] = instrumented_client
        original_init(self, *args, **kwargs)

    openai.OpenAI.__init__ = patched_init
    _client_instrumented = True

    logging_info.info(f"[openai_monitor] Logging OpenAI calls to {LOG_FILE}")
