import json
import os
import re
from datetime import datetime

from scripts.langgraph.travel_claims_agent.nodes_core.context import info_logger
from utils.fraud_routing import get_fraud_classifier
from utils.log_safety import sanitize_log_value

from config.paths import FRAUD_DEBUG_LOG_PATH


def fraud_classifier_node(state):
    threshold = 0.7

    info_logger.info(" [fraud_classifier_node] Starting fraud detection...")

    try:
        from scripts.langgraph.travel_claims_agent.graphs import memory

        if hasattr(memory, "memory"):
            memory.memory = {}
            info_logger.info(
                "[fraud_classifier_node] MemorySaver cache cleared (safety reset)."
            )
    except Exception as e:
        info_logger.warning(f"[fraud_classifier_node] Memory reset failed: {e}")

    if state.get("messages"):
        unique_messages = []
        seen_contents = set()
        for m in state["messages"]:
            if m.content.strip() not in seen_contents:
                unique_messages.append(m)
                seen_contents.add(m.content.strip())
        state["messages"] = unique_messages

    extraction_window = max(1, state.get("extraction_window", 5))
    messages_from_conv_start = state.get("messages_from_conv_start", [])
    messages = state.get("messages", [])

    info_logger.info(
        {
            "node": "fraud_classifier_node",
            "debug": {
                "len_messages": len(messages),
                "len_messages_from_conv_start": len(messages_from_conv_start),
                "extraction_window": extraction_window,
                "last_msg": messages[-1].content if messages else None,
            },
        }
    )

    user_msgs = [
        m.content.strip() for m in messages if getattr(m, "type", None) == "human"
    ]

    normalized_msgs = []
    seen_msgs = set()
    for um in user_msgs:
        norm = re.sub(r"\s+", " ", um.lower().strip())
        if any(norm in seen for seen in seen_msgs) or any(
            seen in norm for seen in seen_msgs
        ):
            continue
        seen_msgs.add(norm)
        normalized_msgs.append(um)

    recent_user_text = " | ".join(normalized_msgs[-2:]) if normalized_msgs else ""

    full_text = " | ".join(
        [m.content.strip() for m in messages if getattr(m, "type", None) == "human"]
    )
    txt = full_text.strip()

    trigger = "i want to make a claim"
    matches = [m.start() for m in re.finditer(trigger, txt.lower())]
    if matches:
        txt = txt[matches[-1] :]

    policy_blocks = re.findall(
        r"(Policy\s+TPL-[A-Za-z0-9-]+.*?destination:\s*\w+)", txt, re.DOTALL
    )
    if policy_blocks:
        txt = policy_blocks[-1]

    txt = re.sub(r"[\n\r]+", " ", txt)
    txt = re.sub(r"\s{2,}", " ", txt)
    txt = txt.strip('}" ').replace('""', '"')

    last_policy_idx = txt.lower().rfind("policy ")
    if last_policy_idx != -1:
        txt = txt[last_policy_idx:]

    conversation_text = txt
    info_logger.info(
        f"[FRAUD DEBUG] Full concatenated text (sanitized): {conversation_text}"
    )

    conversation_text = txt if txt else recent_user_text
    info_logger.info(f"[FRAUD DEBUG] Full concatenated text: {conversation_text}")

    try:
        model = get_fraud_classifier()
        info_logger.info("[fraud_classifier_node] Model loaded successfully.")
    except Exception as e:
        info_logger.error(f"[fraud_classifier_node] Failed to load classifier: {e}")
        state["interaction_validity"] = "true"
        state["confidence"] = 1.0
        return {"routing_decision": "create_claim_node"}

    try:
        result = model.predict(conversation_text)
        prob_fraud = result.get("prob", 0.0)
        label = "fraudulent" if prob_fraud >= threshold else "true"
        avg_score = prob_fraud
        per_turn_scores = [prob_fraud]

        info_logger.info(
            f"[FRAUD DEBUG] Full conversation prob={prob_fraud:.3f}, label={label}"
        )
        info_logger.info("------------------------------")
        info_logger.info(
            f"[DEBUG FRAUD INPUT] Conversation sent to model:\n{conversation_text}"
        )
        info_logger.info(
            f"[DEBUG FRAUD INPUT] Length (chars): {len(conversation_text)}"
        )
        info_logger.info("------------------------------")

    except Exception as e:
        info_logger.error(f"[fraud_classifier_node] Error running classifier: {e}")
        label, avg_score, per_turn_scores = "true", 1.0, []

    if label == "fraudulent":
        routing = "escalate"
        info_logger.info("[ALERT] Fraud detected -> escalating to human review.")
    else:
        routing = "create_claim_node"
        info_logger.info(
            "[OK] Claim considered legitimate -> proceeding with creation."
        )

    fnol_data = state.get("fnol_data", {})
    raw_policy_id = (
        fnol_data.get("policy_id")
        if isinstance(fnol_data, dict)
        else getattr(fnol_data, "policy_id", None)
    )
    masked_policy_id = sanitize_log_value({"policy_id": raw_policy_id}).get("policy_id")
    safe_conversation_excerpt = sanitize_log_value(conversation_text[:500])

    trace_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "policy_id": masked_policy_id,
        "label": label,
        "confidence": round(float(avg_score), 4),
        "routing_action": routing,
        "persona": state.get("persona")[-1] if state.get("persona") else None,
        "raw_per_turn": [round(s, 4) for s in per_turn_scores],
        "conversation_excerpt": safe_conversation_excerpt,
    }

    os.makedirs(os.path.dirname(FRAUD_DEBUG_LOG_PATH), exist_ok=True)
    with open(FRAUD_DEBUG_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(trace_entry, ensure_ascii=False) + "\n")
        info_logger.info(
            "[fraud_classifier_node] Fraud trace persisted to logs/fraud_debug_log.jsonl "
            f"policy_id={masked_policy_id} label={trace_entry.get('label')} "
            f"route={trace_entry.get('routing_action')}"
        )

    info_logger.info(
        f"[fraud_classifier_node] Label={label}, Prob={avg_score:.3f}, Route={routing}"
    )

    state["interaction_validity"] = label
    state["confidence"] = avg_score
    state["raw_per_turn"] = per_turn_scores
    state["fraud_flag"] = label == "fraudulent"

    return {"routing_decision": routing}
