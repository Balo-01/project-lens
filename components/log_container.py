import json
import streamlit as st
from utils.openai_monitor import trace_dict


@st.dialog("Full Log")
def show_log_modal():
    conversation_id = st.session_state.get('session_id')
    messages = trace_dict.get(conversation_id, [])

    if messages:
        for idx, message in enumerate(messages, 1):
            st.markdown(
                f"<b>Message {idx}:</b><br>"
                f" - <b>Timestamp:</b> {message['message_timestamp']}<br>"
                f" - <b>Persona:</b> {message['persona']}<br>"
                f" - <b>Mode:</b> {message['mode']}<br>"
                f" - <b>Message:</b> {message['message']}<br>",
                unsafe_allow_html=True,
            )
            for api_idx, api_call in enumerate(message.get("api_calls", []), 1):
                st.markdown(
                    f"&nbsp;&nbsp;<b>API Call {api_idx}:</b><br>"
                    f"&nbsp;&nbsp; - <b>Call timestamp:</b> {api_call['call_timestamp']}<br>"
                    f"&nbsp;&nbsp; - <b>Method:</b> {api_call['method']}<br>"
                    f"&nbsp;&nbsp; - <b>Endpoint:</b> {api_call['endpoint']}<br>"
                    f"&nbsp;&nbsp; - <b>Duration:</b> {api_call['duration']}<br>"
                    f"&nbsp;&nbsp; - <b>Status code:</b> {api_call['status_code']}<br>"
                    f"&nbsp;&nbsp; - <b>Error:</b> {api_call['error'] or 'No Error'}<br>",
                    unsafe_allow_html=True,
                )
            st.markdown("<hr>", unsafe_allow_html=True)
    else:
        st.info("No trace found for this conversation.")

def render_log_container():
    st.subheader("🧭 Traces log")

    if st.session_state.get('show_log_modal', False) and not st.session_state.get('_dialog_full_log', False):
        st.session_state['show_log_modal'] = False

    if st.sidebar.button("Show Full Log"):
        st.session_state['show_log_modal'] = True

    if st.session_state.get('show_log_modal', False):
        show_log_modal()

    conversation_id = st.session_state.get('session_id')
    last_message = None

    if conversation_id and conversation_id in trace_dict and trace_dict[conversation_id]:
        last_message = trace_dict[conversation_id][-1]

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
        formatted = [f"<b>Message timestamp:</b> {last_message['message_timestamp']}<br>"
                     f"<b>Persona:</b> {last_message['persona']}<br>"
                     f"<b>Mode:</b> {last_message['mode']}<br>"
                     f"<b>Message:</b> {last_message['message']}<br>"]
        total_wait_time = 0.0

        for api_call in last_message.get("api_calls", []):
            duration = api_call.get("duration", "0.00s")

            try:
                if isinstance(duration, str) and duration.endswith("s"):
                    duration_sec = float(duration[:-1])
                else:
                    duration_sec = float(duration)
            except (TypeError, ValueError) as e:
                st.sidebar.warning(f"Could not parse duration '{duration}': {e}")
                duration_sec = 0.0

            total_wait_time += duration_sec

            formatted.append(
                f"<b>API Call:</b><br>"
                f" - <b>Call timestamp:</b> {api_call['call_timestamp']}<br>"
                f" - <b>Method:</b> {api_call['method']}<br>"
                f" - <b>Endpoint:</b> {api_call['endpoint']}<br>"
                f" - <b>Duration:</b> {api_call['duration']}<br>"
                f" - <b>Status code:</b> {api_call['status_code']}<br>"
                f" - <b>Error:</b> {api_call['error'] or 'No Error'}<br>"
            )

        formatted.append(f"<b>Total wait time: {total_wait_time:.2f} s</b>")
        st.sidebar.markdown(
            f'<div class="sidebar-content">{"<br>".join(formatted)}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.sidebar.info("No trace found for this conversation.")
