from __future__ import annotations

import json
import streamlit as st
from logging import Logger
from typing import  Tuple, Any

from nemoguardrails import RailsConfig, LLMRails

_NEMO = LLMRails(RailsConfig.from_path("config/config_guardrails"))

print("Initialised _NEMO")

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
        Logs and (optionally) displays the safety gate and JSON results for a rails pass.

        This helper:
          1) Logs the gate decision found in `result.output_data.response` when present.
          2) Extracts the JSON completions for tasks whose names start with
             `content_safety_check_input` or `content_safety_check_output`,
             logs them, and shows them in Streamlit expanders if the
             `show_guardrails_json` toggle is enabled.

        Args:
            result (Any): The NeMo Guardrails result object from `_NEMO.generate(...)`.
            logger (Logger): Logger used for audit/debug output.
            where (str): A short label indicating the stage, e.g. `"input"` or `"output"`.

        Returns:
            None
    """
    try:
        # Gate summary (if NeMo computed a policy decision)
        od = getattr(result, "output_data", {}) or {}
        if "response" in od:
            logger.info("[guardrails:%s][gate] %s", where, od["response"])
            # Optional Streamlit visualization, controlled by a checkbox
            if st.session_state.get("show_guardrails_json"):
                with st.expander(f"Guardrails gate ({where})"):
                    st.write(od["response"])

        # Extract and present the raw safety-task JSONs
        calls = _extract_llm_calls(result)
        for call in calls:
            task = getattr(call, "task", "") or ""
            completion = getattr(call, "completion", "") or ""

            # Only show the configured safety tasks
            if task.startswith("content_safety_check_input") or task.startswith("content_safety_check_output"):
                # Try to parse JSON; if not strict JSON, show raw text
                try:
                    parsed = json.loads(completion)
                except Exception:
                    parsed = completion

                logger.info("[guardrails:%s][%s] %s", where, task, parsed)

                if st.session_state.get("show_guardrails_json"):
                    with st.expander(f"{task} JSON ({where})"):
                        try:
                            st.json(parsed)      # Pretty JSON when possible
                        except Exception:
                            st.code(str(parsed)) # Raw/fallback

    except Exception as e:
        # Non-fatal; keep the conversation flowing even if introspection fails
        logger.info("Failed to emit guardrails JSON (%s): %s", where, e)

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

def guardrails_check_input(question: str, logger: Logger) -> Tuple[bool, str]:
    """
        Runs NeMo input rails against a raw user question and surfaces safety JSON.

        Internally requests logging for `llm_calls` and `activated_rails` so the
        content-safety JSON from your `prompts.yml` can be captured and displayed.

        Args:
            question (str): The user's raw input question.
            logger (Logger): Logger for audit/debug messages.

        Returns:
            Tuple[bool, str]: A pair `(is_blocked, sanitized_question)` where
                `is_blocked` is True if the input should be blocked,
                and `sanitized_question` is the (currently unchanged) question.
    """
    res = _NEMO.generate(
        messages=[{"role": "user", "content": question}],
        options={
            "rails": ["input"],
            # Ask NeMo to retain call details so we can show JSON completions
            "log": {"llm_calls": True, "activated_rails": True},
            "output_vars": True,
        },
    )

    # Log and optionally render the gate + JSON completions in the UI
    _emit_safety_json(res, logger, where="input")

    # Decide if the message is blocked by policy
    is_blocked = _blocked(res)
    logger.info("Question: %s", question)
    logger.info("Input guardrails checked. Blocked: %s", is_blocked)

    # You could sanitize here (redact PII, etc.). Currently we pass-through.
    return is_blocked, question
def guardrails_check_output(user_text: str, reply: str, logger: Logger) -> bool:
    """
        Runs NeMo output rails to validate a candidate assistant reply and surfaces safety JSON.

        Internally requests logging for `llm_calls` and `activated_rails` so the
        content-safety JSON from your `prompts.yml` can be captured and displayed.

        Args:
            user_text (str): The (sanitized) user message that prompted the reply.
            reply (str): The assistant's candidate reply to validate.
            logger (Logger): Logger for audit/debug messages.

        Returns:
            bool: True if the reply should be blocked by policy, False otherwise.
    """
    res = _NEMO.generate(
        messages=[
            {"role": "user", "content": user_text},
            {"role": "assistant", "content": reply},
        ],
        options={
            "rails": ["output"],
            # Ask NeMo to retain call details so we can show JSON completions
            "log": {"llm_calls": True, "activated_rails": True},
            "output_vars": True,
        },
    )

    # Log and optionally render the gate + JSON completions in the UI
    _emit_safety_json(res, logger, where="output")

    # Decide if the candidate reply is blocked by policy
    is_blocked = _blocked(res)
    logger.info("Output guardrails checked. Blocked: %s", is_blocked)
    return is_blocked
