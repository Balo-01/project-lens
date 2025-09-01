import streamlit as st
import uuid
from scripts.backend import save_message, load_history, reset_session
from utils.chat_utils import process_question

# Page config
st.set_page_config(page_title="ProjectLens Chatbot", layout="centered")
st.title("🧠 ProjectLens Chatbot")

# 🔹 1. Inițializare sesiune (ID + istoric)
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages_loaded" not in st.session_state:
    history = load_history(st.session_state.session_id)
    st.session_state.messages = history or []
    st.session_state.messages_loaded = True

# 🔹 2. Stare pentru UI
if "disabled" not in st.session_state:
    st.session_state.disabled = False

if "last_user_message" not in st.session_state:
    st.session_state.last_user_message = None

# 🔹 3. Mesaj de început
if len(st.session_state.messages) == 0:
    welcome = {"role": "assistant", "content": "Hi there! How can I help you today?"}
    st.session_state.messages.append(welcome)
    save_message(st.session_state.session_id, "assistant", welcome["content"])

# 🔹 4. Afișează conversația
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 🔹 5. Feedback după reset
if st.session_state.get("new_session_started"):
    st.success("✅ New conversation started.")
    del st.session_state["new_session_started"]

# 🔹 6. Gestionare input user
if not st.session_state.disabled:
    prompt = st.chat_input("Type your message here...", disabled=False)

    if prompt:
        # Salvează și afișează mesajul utilizatorului
        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message(st.session_state.session_id, "user", prompt)

        st.session_state.last_user_message = prompt
        st.session_state.disabled = True
        st.rerun()
else:
    st.chat_input("Processing your message, please wait...", disabled=True)

# 🔹 7. Procesare răspuns GPT
if st.session_state.disabled and st.session_state.last_user_message:
    with st.chat_message("assistant"):
        container = st.empty()
        with st.spinner("Thinking..."):
            reply = process_question(st.session_state.last_user_message)
        container.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})
    save_message(st.session_state.session_id, "assistant", reply)

    st.session_state.disabled = False
    st.session_state.last_user_message = None
    st.rerun()

# 🔹 8. Sidebar: Reset session
with st.sidebar:
    st.subheader("🧹 Session Controls")
    st.markdown(f"**Session ID**: `{st.session_state.session_id[:8]}...`")

    if st.sidebar.button("🔄 Start new conversation"):
        # DOAR creează un nou session_id și mesaj de început
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = [{
            "role": "assistant",
            "content": "Hi there! How can I help you today?"
        }]
        save_message(st.session_state.session_id, "assistant", st.session_state.messages[0]["content"])

        st.session_state.messages_loaded = True
        st.session_state.disabled = False
        st.session_state.last_user_message = None
        st.session_state.new_session_started = True
        st.rerun()

