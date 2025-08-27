import streamlit as st
import uuid
from scripts.backend import save_message, load_history, reset_session

st.set_page_config(page_title="Chat with Memory", layout="centered")
st.title("🧠 Chat with History Tracker")

# 🔹 1. Inițializare sesiune
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

# 🔹 2. Încarcă istoricul din fișier JSON
if "messages_loaded" not in st.session_state:
    history = load_history(st.session_state.session_id)
    st.session_state.messages = history or []
    st.session_state.messages_loaded = True

# 🔹 3. Adaugă mesaj de bun venit dacă istoricul e gol
if len(st.session_state.messages) == 0:
    st.session_state.messages.append({
        "role": "assistant",
        "content": "Hi there! How can I help you today?"
    })

# 🔹 4. Afișare conversație existentă
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 🔹 5. Input utilizator
if prompt := st.chat_input("Type your message here..."):

    # Afișează mesajul user-ului
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    save_message(st.session_state.session_id, "user", prompt)

    # Răspuns (momentan doar un echo)
    response = prompt  # <- înlocuiește ulterior cu apel la model
    st.chat_message("assistant").markdown(response)
    st.session_state.messages.append({"role": "assistant", "content": response})
    save_message(st.session_state.session_id, "assistant", response)

# 🔹 6. Sidebar – control sesiune
with st.sidebar:
    st.subheader("🧹 Session Controls")
    st.markdown(f"**Session ID**: `{st.session_state.session_id[:8]}...`")

    if st.button("🔄 Start new conversation"):
        old_id = st.session_state.session_id

        # Generează un nou ID și golește UI-ul
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = [{
            "role": "assistant",
            "content": "Hi there! How can I help you today?"
        }]
        st.session_state.messages_loaded = True  # evită reîncărcarea istoricului vechi

        st.success(f"Started new session (old ID: {old_id[:8]}...)")
        st.rerun()
