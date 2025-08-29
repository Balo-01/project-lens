"""
This script sets up a simple chatbot interface using Streamlit.
It allows users to interact with a chatbot, displaying messages in a chat format.
The chatbot processes user input and generates responses using a custom function.
"""

import streamlit as st
import uuid
from scripts.backend import save_message, load_history, reset_session


############################################################
# Page Configuration #
############################################################


st.set_page_config(page_title="ProjectLens Chatbot", layout="centered")
st.title("🧠 ProjectLens Chatbot")


############################################################
# Session State for message history #
############################################################


# 🔹 1. Session initialization
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

# 🔹 2. Load conversation history from JSON file
if "messages_loaded" not in st.session_state:
    history = load_history(st.session_state.session_id)
    st.session_state.messages = history or []
    st.session_state.messages_loaded = True

# 🔹 3. Internal state for UI
if "disabled" not in st.session_state:
    st.session_state.disabled = False

if "last_user_message" not in st.session_state:
    st.session_state.last_user_message = None

# 🔹 4. Initial welcome message (if no other messages exist)
if len(st.session_state.messages) == 0:
    st.session_state.messages.append(
        {"role": "assistant", "content": "Hi there! How can I help you today?"}
    )

############################################################
# Handling new user input & response processing #
############################################################

# 🔹 5. Show confirmation message if a new session was started
if st.session_state.get("new_session_started"):
    st.success("✅ New conversation started.")
    del st.session_state.new_session_started

# 🔹 6. Display conversation history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 🔹 7. Handle user input based on state
if not st.session_state.disabled:
    prompt = st.chat_input("Type your message here...")

    if prompt:
        # Show and save user message
        st.chat_message("user").markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message(st.session_state.session_id, "user", prompt)

        # Save prompt for processing after rerun
        st.session_state.last_user_message = prompt
        st.session_state.disabled = True
        st.rerun()
else:
    # Disable chat input while processing
    st.chat_input("Processing your message, please wait...", disabled=True)

# 🔹 8. Process assistant response after rerun
if st.session_state.disabled and st.session_state.last_user_message:
    with st.chat_message("assistant"):
        container = st.empty()
        with st.spinner("Thinking..."):
            response = (
                st.session_state.last_user_message
            )  # Replace with actual model call
        container.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
    save_message(st.session_state.session_id, "assistant", response)

    st.session_state.disabled = False
    st.session_state.last_user_message = None
    st.rerun()

# 🔹 9. Sidebar – session reset control
with st.sidebar:
    st.subheader("🧹 Session Controls")
    st.markdown(f"**Session ID**: `{st.session_state.session_id[:8]}...`")

    if st.button("🔄 Start new conversation"):
        old_id = st.session_state.session_id
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = [
            {"role": "assistant", "content": "Hi there! How can I help you today?"}
        ]
        st.session_state.messages_loaded = True
        st.session_state.disabled = False
        st.session_state.last_user_message = None
        st.session_state.new_session_started = True
        st.rerun()
