import json
import streamlit as st
from pathlib import Path


@st.dialog("Full Log")
def show_log_modal():
    st.markdown(
        "<b>Here the whole log conversation will be shown</b><br><br>",
        unsafe_allow_html=True,
    )
    if st.button("Close", key="close_log_modal"):
        st.session_state['show_log_modal'] = False
        st.rerun()


def render_log_container():
    # Show Full Log button in sidebar
    if st.sidebar.button("Show Full Log"):
        st.session_state['show_log_modal'] = True

    # Show modal if flag is set
    if st.session_state.get('show_log_modal', False):
        show_log_modal()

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

    base_dir = Path('logs')
    log_path = base_dir / 'openai_monitor.log'

    # try:
    #     with open(log_path, "r", encoding="utf-8") as f:
    #         lines = f.readlines()
    #
    #     if lines:
    #         groups = []
    #         current_group = []
    #
    #         for line in lines:
    #             try:
    #                 record = json.loads(line)
    #
    #                 if all(k in record for k in ("timestamp", "conversation_id")):
    #                     if current_group:
    #                         groups.append(current_group)
    #                     current_group = [record]
    #                 elif all(k in record for k in ("persona", "mode", "message")):
    #                     if current_group:
    #                         groups.append(current_group)
    #                     current_group = [record]
    #                 else:
    #                     if current_group:
    #                         current_group.append(record)
    #             except Exception:
    #                 continue
    #
    #         if current_group:
    #             groups.append(current_group)
    #
    #         last_group = groups[-1:] if groups else []
    #         formatted_groups = []
    #         for group in last_group:
    #             formatted = []
    #             total_wait_time = 0.0
    #             for record in group:
    #                 ts = record.get("timestamp", "")
    #                 if all(k in record for k in ("persona", "mode", "message")):
    #                     formatted.append(
    #                         f"[{ts}]<br>Message: {record['message']} - {record['mode']} - {record['persona']}"
    #                     )
    #                 else:
    #                     method = record.get("method", "")
    #                     endpoint = record.get("endpoint", "")
    #                     duration = record.get("duration", 0)
    #                     # Parse duration like "1.09s" to seconds
    #                     try:
    #                         if isinstance(duration, str) and duration.endswith("s"):
    #                             duration_sec = float(duration[:-1])
    #                         else:
    #                             duration_sec = float(duration)
    #                         total_wait_time += duration_sec
    #                     except Exception:
    #                         duration_sec = duration
    #                     status = record.get("status_code", "")
    #                     error = record.get("error", "")
    #                     error_str = f"Error: {error}" if error else "No Error"
    #                     formatted.append(
    #                         f"[{ts}]<br>{method}: {endpoint} ({duration})<br>Status code: {status}<br>{error_str}"
    #                     )
    #             formatted.append(f"<b>Total wait time: {total_wait_time:.2f} s</b>")
    #             formatted_groups.append("<br><br>".join(formatted))
    #
    #         st.sidebar.markdown(
    #             f'<div class="sidebar-content">{"<hr><br>".join(formatted_groups)}</div>',
    #             unsafe_allow_html=True,
    #         )
    #     else:
    #         st.sidebar.info("No trace found")
    # except Exception as e:
    #     st.sidebar.error(f"Could not read log: {e}")
