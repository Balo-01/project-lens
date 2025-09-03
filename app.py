"""
This script sets up a simple chatbot interface using Streamlit.
It allows users to interact with a chatbot, displaying messages in a chat format.
The chatbot processes user input and generates responses using a custom function.
"""

############################################################
                # Imports #
############################################################


import streamlit as st
import uuid
from scripts.backend import save_message, load_history
from utils.chat_utils import process_question, init_chatbot
from utils.policy_setup import policy_prompt_builder

############################################################
                # Page Configuration #
############################################################

st.set_page_config(page_title="ProjectLens Chatbot", layout="centered")
st.title("🧠 ProjectLens Chatbot")


############################################################
        # Session State for message history #
############################################################

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = (
        "Your name is ProjectLens. "
        "You are a friendly and helpful insurance assistant. "
        "Respond in a friendly, clear and concise manner. "
        "Behavior: Only answer when you're confident. "
        "Do not make up facts or invent information. "
        "If not sure, admit that you don't know and ask more questions."
    )
    policy_prompt = policy_prompt_builder(
        pdf_paths=[
            "projectlens_master_expanded.pdf",
            # add more PDFs here if you want
        ],
        max_pages=None,
        size_cap_mb=80,
        clean=True,
        band_lines=3,
    )
    st.session_state.system_prompt = (
            st.session_state.system_prompt + "\n\n" + policy_prompt
    )

if "messages_loaded" not in st.session_state:
    history = load_history(st.session_state.session_id)
    st.session_state.messages = history or []
    st.session_state.messages_loaded = True

if "models" not in st.session_state:
    init_chatbot(place='basic')

if "disabled" not in st.session_state:
    st.session_state.disabled = False

if "last_user_message" not in st.session_state:
    st.session_state.last_user_message = None

# Add a default assistant welcome message (only once at the beginning)
if len(st.session_state.messages) == 0:
    welcome = {"role": "assistant", "content": "Hi there! How can I help you today?"}
    st.session_state.messages.append(welcome)
    save_message(st.session_state.session_id, "assistant", welcome["content"])

############################################################
            # Chat Loop & Display #
############################################################

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]): # Chat bubbles depending on role
        st.markdown(msg["content"]) # Display the content of the message

############################################################
    # Handling new user input & response processing #
############################################################

if st.session_state.get("new_session_started"):
    st.success("✅ New conversation started.")
    del st.session_state["new_session_started"]

# When the app is not currently processing, show an enabled chat input.
if not st.session_state.disabled:
    prompt = st.chat_input("Type your message here...", disabled=False) # Prompt for user input

    if prompt:
        # Save user's message to the session state
        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message(st.session_state.session_id, "user", prompt)
        
        # Save the prompt for processing after rerun
        st.session_state.last_user_message = prompt
        st.session_state.disabled = True # Disable input to prevent multiple submissions
        st.rerun() # Rerun the app to update the chat display
else:
    st.chat_input("Processing your message, please wait...", disabled=True)

    # Assistant reply area
    # Process the last user message if input is disabled
if st.session_state.disabled and st.session_state.last_user_message:
    with st.chat_message("assistant"):
        container = st.empty() # Reserve a container to stream the reply
        with st.spinner("Thinking..."):
            reply = process_question(
                st.session_state.last_user_message, 
                st.session_state.models["basic"], 
                st.session_state.system_prompt, 
                st.session_state.messages
            )
        container.markdown(reply) # Display the assistant’s response

    st.session_state.messages.append({"role": "assistant", "content": reply})
    save_message(st.session_state.session_id, "assistant", reply)

    st.session_state.disabled = False # Re-enable input after processing
    st.session_state.last_user_message = None 
    st.rerun()

# 🔹 8. Sidebar: Reset session
with st.sidebar:
    st.subheader("🧹 Session Controls")
    st.markdown(f"**Session ID**: `{st.session_state.session_id[:8]}...`")

    if st.sidebar.button("🔄 Start new conversation"):
        # Creates new session id and resets messages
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

