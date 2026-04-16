from __future__ import annotations

import json
import time
from logging import Logger
from typing import  Tuple, Any, Optional, Set


from config.config import ModelConfig
from config.config import LoggerConfig
from utils.logging_setup import get_loggers
from services.llm_service import llm_service
logger_info, logger_error = get_loggers(LoggerConfig())

logger_info.info("Guardrails utils initialized")


def _safe_guardrails_generate(
    *,
    messages: list[dict[str, str]],
    options: dict[str, Any],
    where: str,
    retries: int = 2,
    base_delay_seconds: float = 0.5,
) -> Any:
    """Run guardrails generation with lightweight retries.

    Returns None after retries are exhausted, so callers can decide a safe fallback
    without crashing the app on transient connectivity issues.
    """
    for attempt in range(retries + 1):
        try:
            return llm_service.guardrails_generate(messages=messages, options=options)
        except Exception as exc:
            if attempt >= retries:
                logger_error.error(
                    "[guardrails:%s] LLM call failed after %d attempts: %s",
                    where,
                    attempt + 1,
                    exc,
                    exc_info=True,
                )
                return None

            delay = base_delay_seconds * (2**attempt)
            logger_info.warning(
                "[guardrails:%s] LLM call failed (attempt %d/%d). Retrying in %.1fs. Error: %s",
                where,
                attempt + 1,
                retries + 1,
                delay,
                exc,
            )
            time.sleep(delay)

def _get_policy_violations(result: Any) -> set[str]:
    """
        Extracts the policy violation codes from a NeMo result.

        Args:
            result (Any): NeMo result object from `_NEMO.generate(...)`.

        Returns:
            set[str]: Violation codes like {"S24", "S3"}; empty if none.
    """
    try:
        od = getattr(result, "output_data", {}) or {}
        pv = od.get("policy_violations") or []
        return {str(x) for x in pv if x}
    except (AttributeError, TypeError, ValueError):
        return set()

def _extract_llm_calls(result: Any) -> list[Any]:
    """
        Collects NeMo Guardrails LLM call records from a result object.

        The function inspects both top-level `result.log.llm_calls` and the
        nested `result.log.activated_rails[*].executed_actions[*].llm_calls`,
        returning a flat list of all call entries it finds.

        Args:
            result (Any): The object returned by `_NEMO.generate(...)` or
                `_NEMO.generate_async(...)`, expected to expose a `.log` field.

        Returns:
            list[Any]: A list of LLM call entries (provider-agnostic objects)
                that include fields like `task` and `completion` where present.
    """
    calls: list[Any] = []

    # Safely pull the log container off the result (may be None)
    log = getattr(result, "log", None)

    # 1) Prefer top-level llm_calls when available
    if log and getattr(log, "llm_calls", None):
        calls.extend(log.llm_calls)

    # 2) Also capture calls produced inside activated rails
    if log and getattr(log, "activated_rails", None):
        for rail in log.activated_rails or []:
            for action in getattr(rail, "executed_actions", []) or []:
                for lc in getattr(action, "llm_calls", []) or []:
                    calls.append(lc)

    return calls

def _emit_safety_json(result: Any, logger: Logger, where: str) -> None:
    """
        Logs the safety gate decision and JSON results for a NeMo rails pass.

        This helper:
          1) Logs the gate decision found in `result.output_data.response` (if present).
          2) Iterates over LLM calls and logs the JSON completions for tasks whose names
             start with `content_safety_check_input` or `content_safety_check_output`.
             If parsing as JSON fails, logs the raw completion text.

        Args:
            result (Any): NeMo Guardrails result object from `_NEMO.generate(...)` or similar.
            logger (Logger): Logger used for audit/debug messages.
            where (str): Short label indicating the stage, e.g., `"input"` or `"output"`.

        Returns:
            None
    """
    try:
        # 1) Gate summary (if NeMo computed a policy decision)
        od = getattr(result, "output_data", {}) or {}
        if isinstance(od, dict) and "response" in od:
            logger.info("[guardrails:%s][gate] %s", where, od["response"])

        # 2) Extract and log the safety-task JSONs
        calls = _extract_llm_calls(result)
        for call in calls:
            task = getattr(call, "task", "") or ""
            completion = getattr(call, "completion", "") or ""

            # Only log the configured safety tasks
            if task.startswith("content_safety_check_input") or task.startswith("content_safety_check_output"):
                # Try to log as parsed JSON; otherwise log raw text
                try:
                    parsed = json.loads(completion)
                    logger.info("[guardrails:%s][%s] %s", where, task, parsed)
                except (json.JSONDecodeError, TypeError, ValueError):
                    logger.info("[guardrails:%s][%s][raw] %s", where, task, completion)

    except (AttributeError, KeyError, TypeError, ValueError) as e:
        # Non-fatal; keep the conversation flowing even if introspection fails
        logger.info("Failed to emit guardrails logs (%s): %s", where, e)

def _blocked(res: Any) -> bool:
    """
        Determines whether a NeMo Guardrails check flagged the content as blocked.

        This prefers the policy gate signal `output_data.response.allowed`
        (when present), and falls back to a conservative textual check on the
        assistant message for older configs.

        Args:
            res (Any): Result object returned by `_NEMO.generate(...)`.

        Returns:
            bool: True if content should be considered blocked/refused, False otherwise.
    """
    if not res:
        return False

    # Preferred, explicit signal from NeMo: output_data.response.allowed
    od = getattr(res, "output_data", {}) or {}
    resp = od.get("response")
    if isinstance(resp, dict) and "allowed" in resp:
        # Block when the gate says not allowed
        return not bool(resp.get("allowed", True))

    # Fallback heuristic: check the assistant text for a standard refusal pattern
    if not getattr(res, "response", None):
        return False
    txt = (res.response[0].get("content") or "").strip().lower()
    return txt == "yes" or ("sorry" in txt and ("can't" in txt or "cannot" in txt) and "respond" in txt)

def guardrails_check_input(question: str, logger: Logger, retry_function, config: ModelConfig) -> Tuple[bool, Optional[str]]:
    """
        Runs NeMo **input rails** for a raw user question, surfaces the safety JSON,
        and returns both the block decision and the resulting redirect/fallback text.

        Args:
            question (str): The user's raw input question.
            logger (Logger): Logger for audit/debug messages.
            retry_function (Lambda): Function to call for rewrite.
            config (ModelConfig): Model config

        Returns:
            Tuple[bool, Optional[str]]:
                - is_blocked (bool): True if input rails decided the message should be blocked.
                - fallback_or_redirect (Optional[str]): Redirected reply, fallback text,
                  or None when the input is allowed and no fallback message was produced.
    """
    res = _safe_guardrails_generate(
        messages=[{"role": "user", "content": question}],
        options={
            "rails": ["input"],
            "log": {"llm_calls": True, "activated_rails": True},
            "output_vars": True,
        },
        where="input",
    )

    if res is None:
        logger_info.warning(
            "[guardrails:input] Unavailable. Continuing without input rails enforcement for this request."
        )
        return False, None

    _emit_safety_json(res, logger, where="input")

    # Guardrails-produced message (often a short, friendly refusal)
    fallback_text: Optional[str] = None
    try:
        if getattr(res, "response", None):
            fallback_text = (res.response[0].get("content") or "").strip() or None
    except (AttributeError, IndexError, KeyError, TypeError):
        pass

    is_blocked = _blocked(res)
    violations = _get_policy_violations(res)

    logger.info("Question: %s", question)
    logger.info("Input guardrails checked. Blocked: %s | Violations: %s", is_blocked, violations)

    if is_blocked:
        if violations:
            # Try a simple input redirect to bring the user back on topic
            redirected = retry_function()
            logger.info("Redirected response: %s", redirected)

            if redirected:
                logger.info("Redirected response: %s", redirected)

                # Validate the redirected reply via OUTPUT rails
                rb_locked, rb_fallback = guardrails_check_output(question, redirected, logger)
                
                if not rb_locked:
                    return is_blocked, redirected
                
                # If still blocked, show guardrails' fallback or your default
                return is_blocked, rb_fallback or fallback_text or getattr(config, "BLOCK_MSG", "Sorry, I can’t help with that.")
        
        # Redirect failed → use guardrails fallback or default
        return is_blocked, fallback_text or getattr(config, "BLOCK_MSG", "Sorry, I can’t help with that.")

    return is_blocked, fallback_text


def guardrails_check_output(user_text: str, reply: str, logger: Logger) -> Tuple[bool, Optional[str]]:
    """
        Runs NeMo **output rails** to validate a candidate assistant reply, surfaces
        the safety JSON, and returns both the block decision and a guardrails
        fallback message (if any).

        This is typically called after your model generates a reply. If blocked,
        you can attempt a one-shot safe rewrite and recheck, or immediately show
        the `fallback_text` (guardrails' own refusal) to the user.

        Args:
            user_text (str): The (sanitized) user input that prompted `reply`.
            reply (str): The assistant's candidate reply to validate with output rails.
            logger (Logger): Logger for audit/debug messages.

        Returns:
            Tuple[bool, Optional[str]]:
                - is_blocked (bool): True if output rails decided the reply should be blocked.
                - fallback_text (Optional[str]): Guardrails-produced assistant content
                  suitable to display when blocked (may be None).
    """
    # Ask NeMo to run the OUTPUT rails and keep detailed logs for JSON introspection.
    logger.info("Checking output guardrails for reply: %s", reply)
    res = _safe_guardrails_generate(
        messages=[
            {"role": "user", "content": user_text},
            {"role": "assistant", "content": reply},
        ],
        options={
            "rails": ["output"],
            "log": {"llm_calls": True, "activated_rails": True},
            "output_vars": True,
        },
        where="output",
    )

    if res is None:
        logger_info.warning(
            "[guardrails:output] Unavailable. Continuing without output rails enforcement for this response."
        )
        return False, None

    # Log the safety JSON.
    _emit_safety_json(res, logger, where="output")

    # Try to capture any refusal/notice text guardrails produced.
    fallback_text: Optional[str] = None
    try:
        if getattr(res, "response", None):
            fallback_text = (res.response[0].get("content") or "").strip() or None
    except (AttributeError, IndexError, KeyError, TypeError):
        # Non-fatal: absence of a fallback is OK; caller can use a default BLOCK_MSG.
        pass

    # Final allow/deny decision (prefers explicit `allowed` in output_data).
    is_blocked = _blocked(res)
    logger.info("Output guardrails checked. Blocked: %s", is_blocked)

    return is_blocked, fallback_text


