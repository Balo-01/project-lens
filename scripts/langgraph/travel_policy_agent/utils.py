"""Compatibility facade for modularized travel policy utilities.

Implementation lives in `scripts/langgraph/travel_policy_agent/utils_core/`.
All existing utility imports remain supported.
"""

from scripts.langgraph.travel_policy_agent.utils_core import (
    _generate_demo_policy_pdf,
    _make_policy_id,
    build_correction_extraction_prompt,
    build_extraction_prompt,
    build_faq_prompt,
    build_intent_detection_prompt,
    build_prompt_for_persona,
    build_question_prompt,
    build_reply_prompt,
    build_topic_classification_prompt,
    find_next_field,
    find_spec,
    format_value_for_summary,
    get_last_message,
    is_applicable,
    is_unfilled,
    llm_classify_confirmation_prompt,
    save_policy_snapshot,
    select_fields_for_summary,
    update_data,
)

__all__ = [
    "is_unfilled",
    "find_spec",
    "is_applicable",
    "get_last_message",
    "find_next_field",
    "select_fields_for_summary",
    "update_data",
    "format_value_for_summary",
    "build_intent_detection_prompt",
    "build_topic_classification_prompt",
    "build_reply_prompt",
    "build_prompt_for_persona",
    "llm_classify_confirmation_prompt",
    "build_question_prompt",
    "build_extraction_prompt",
    "build_correction_extraction_prompt",
    "build_faq_prompt",
    "_make_policy_id",
    "_generate_demo_policy_pdf",
    "save_policy_snapshot",
]
