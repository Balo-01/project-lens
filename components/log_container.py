import json
import streamlit as st
from utils.openai_monitor import get_trace


@st.dialog("Full Log")
def show_log_modal():
    conversation_id = st.session_state.get("session_id")
    messages = get_trace(conversation_id) if conversation_id else []

    if messages:
        for idx, entry in enumerate(messages, 1):
            event_type = entry.get("event_type", "user_message")
            persona = entry.get("persona", "-")
            mode = entry.get("mode", "-")

            if event_type == "event":
                st.markdown(
                    f"<b>Event {idx}:</b><br>"
                    f" - <b>Timestamp:</b> {entry.get('event_timestamp', '-') }<br>"
                    f" - <b>Persona:</b> {persona}<br>"
                    f" - <b>Mode:</b> {mode}<br>"
                    f" - <b>Event name:</b> {entry.get('event_name', '-') }<br>"
                    f" - <b>Payload:</b> <pre>{json.dumps(entry.get('payload', {}), indent=2, ensure_ascii=False)}</pre>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"<b>Message {idx}:</b><br>"
                    f" - <b>Timestamp:</b> {entry.get('message_timestamp', '-') }<br>"
                    f" - <b>Persona:</b> {persona}<br>"
                    f" - <b>Mode:</b> {mode}<br>"
                    f" - <b>Message:</b> {entry.get('message', '-') }<br>",
                    unsafe_allow_html=True,
                )

                for api_idx, api_call in enumerate(entry.get("api_calls", []), 1):
                    st.markdown(
                        f"&nbsp;&nbsp;<b>API Call {api_idx}:</b><br>"
                        f"&nbsp;&nbsp; - <b>Call timestamp:</b> {api_call.get('call_timestamp', '-')}<br>"
                        f"&nbsp;&nbsp; - <b>Method:</b> {api_call.get('method', '-')}<br>"
                        f"&nbsp;&nbsp; - <b>Endpoint:</b> {api_call.get('endpoint', '-')}<br>"
                        f"&nbsp;&nbsp; - <b>Duration:</b> {api_call.get('duration', '-')}<br>"
                        f"&nbsp;&nbsp; - <b>Status code:</b> {api_call.get('status_code', '-')}<br>"
                        f"&nbsp;&nbsp; - <b>Error:</b> {api_call.get('error') or 'No Error'}<br>",
                        unsafe_allow_html=True,
                    )

            st.markdown("<hr>", unsafe_allow_html=True)
    else:
        st.info("No trace found for this conversation.")


def render_log_container():
    st.subheader("🧭 Traces log")

    if st.session_state.get("show_log_modal", False) and not st.session_state.get(
        "_dialog_full_log", False
    ):
        st.session_state["show_log_modal"] = False

    if st.sidebar.button("Show Full Log"):
        st.session_state["show_log_modal"] = True

    if st.session_state.get("show_log_modal", False):
        show_log_modal()

    conversation_id = st.session_state.get("session_id")
    messages = get_trace(conversation_id) if conversation_id else []
    last_message = messages[-1] if messages else None

    st.sidebar.markdown(
        """
        <style>
        .sidebar-content {
            font-family: monospace;
            font-size: 0.9em;
            background: #f6f6f6;
            border-radius: 6px;
            padding: 8px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    if last_message:
        event_type = last_message.get("event_type", "user_message")
        persona = last_message.get("persona", "-")
        mode = last_message.get("mode", "-")
        formatted = []
        total_wait_time = 0.0

        if event_type == "event":
            formatted.append(
                f"<b>Event timestamp:</b> {last_message.get('event_timestamp', '-')}<br>"
                f"<b>Persona:</b> {persona}<br>"
                f"<b>Mode:</b> {mode}<br>"
                f"<b>Event name:</b> {last_message.get('event_name', '-')}<br>"
                f"<b>Payload:</b> <pre>{json.dumps(last_message.get('payload', {}), indent=2, ensure_ascii=False)}</pre>"
            )
        else:
            formatted.append(
                f"<b>Message timestamp:</b> {last_message.get('message_timestamp', '-')}<br>"
                f"<b>Persona:</b> {persona}<br>"
                f"<b>Mode:</b> {mode}<br>"
                f"<b>Message:</b> {last_message.get('message', '-')}<br>"
            )

            for api_call in last_message.get("api_calls", []):
                duration = api_call.get("duration", "0.00s")
                try:
                    duration_sec = (
                        float(duration[:-1])
                        if isinstance(duration, str) and duration.endswith("s")
                        else float(duration)
                    )
                except Exception:
                    duration_sec = 0.0

                total_wait_time += duration_sec

                formatted.append(
                    f"<b>API Call:</b><br>"
                    f" - <b>Call timestamp:</b> {api_call.get('call_timestamp', '-')}<br>"
                    f" - <b>Method:</b> {api_call.get('method', '-')}<br>"
                    f" - <b>Endpoint:</b> {api_call.get('endpoint', '-')}<br>"
                    f" - <b>Duration:</b> {api_call.get('duration', '-')}<br>"
                    f" - <b>Status code:</b> {api_call.get('status_code', '-')}<br>"
                    f" - <b>Error:</b> {api_call.get('error') or 'No Error'}<br>"
                )

            formatted.append(f"<b>Total wait time: {total_wait_time:.2f} s</b>")

        st.sidebar.markdown(
            f'<div class="sidebar-content">{"<br>".join(formatted)}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.sidebar.info("No trace found for this conversation.")
