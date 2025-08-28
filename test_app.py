import streamlit as st
import uuid
from scripts.backend import save_message, load_history, reset_session

st.set_page_config(page_title="ProjectLens Chatbot", layout="centered")
st.title("🧠 ProjectLens Chatbot")

# 🔹 1. Inițializare sesiune
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

# 🔹 2. Încarcă istoricul din fișier JSON
if "messages_loaded" not in st.session_state:
    history = load_history(st.session_state.session_id)
    st.session_state.messages = history or []
    st.session_state.messages_loaded = True

# 🔹 3. Stare internă pentru UI
if "disabled" not in st.session_state:
    st.session_state.disabled = False

if "last_user_message" not in st.session_state:
    st.session_state.last_user_message = None

# 🔹 4. Mesaj de început (dacă nu există alte mesaje)
if len(st.session_state.messages) == 0:
    st.session_state.messages.append({
        "role": "assistant",
        "content": "Hi there! How can I help you today?"
    })

# 🔹 5. Afișează mesaj dacă tocmai s-a pornit o sesiune nouă
if st.session_state.get("new_session_started"):
    st.success("✅ New conversation started.")
    del st.session_state.new_session_started

# 🔹 6. Afișare istoric conversație
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 🔹 7. Input utilizator – în funcție de stare
if not st.session_state.disabled:
    prompt = st.chat_input("Type your message here...")

    if prompt:
        st.chat_message("user").markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message(st.session_state.session_id, "user", prompt)

        st.session_state.last_user_message = prompt
        st.session_state.disabled = True
        st.rerun()
else:
    st.chat_input("Processing your message, please wait...", disabled=True)

# 🔹 8. Procesare răspuns – după rerun
if st.session_state.disabled and st.session_state.last_user_message:
    with st.chat_message("assistant"):
        container = st.empty()
        with st.spinner("Thinking..."):
            response = st.session_state.last_user_message  # Înlocuiește cu model mai târziu
        container.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
    save_message(st.session_state.session_id, "assistant", response)

    st.session_state.disabled = False
    st.session_state.last_user_message = None
    st.rerun()

# 🔹 9. Sidebar – reset sesiune
with st.sidebar:
    st.subheader("🧹 Session Controls")
    st.markdown(f"**Session ID**: `{st.session_state.session_id[:8]}...`")

    if st.button("🔄 Start new conversation"):
        old_id = st.session_state.session_id
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = [{
            "role": "assistant",
            "content": "Hi there! How can I help you today?"
        }]
        st.session_state.messages_loaded = True
        st.session_state.disabled = False
        st.session_state.last_user_message = None
        st.session_state.new_session_started = True
        st.rerun()
