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
from scripts.backend import save_message, load_history, reset_session
from utils.chat_utils import process_question

############################################################
                # Page Configuration #
############################################################

# Set the page title in browser tab
st.set_page_config(page_title="Chatbot")

# Display the main title on the page
st.title("ProjectLens Chatbot")



############################################################
        # Session State for message history #
############################################################

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages_loaded" not in st.session_state:
    history = load_history(st.session_state.session_id)
    st.session_state.messages = history or []
    st.session_state.messages_loaded = True


if "disabled" not in st.session_state:
    st.session_state.disabled = False

if "last_user_message" not in st.session_state:
    st.session_state.last_user_message = None

if "persona" not in st.session_state: 
    st.session_state.persona = None

# Add a default assistant welcome message (only once at the beginning)
if len(st.session_state.messages) == 0:
    welcome = {"role": "assistant",
        "content": (
            "Welcome to ProjectLens!\n\n"
            "Are you a **Policyholder**, **Prospect**, or **Broker**?\n\n"
            "You can select your role using the buttons below. This helps me tailor my responses to your needs!")
            }
    st.session_state.messages.append(welcome)
    save_message(st.session_state.session_id, "assistant", welcome["content"])

############################################################
            # Chat Loop & Display #
############################################################

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):  # Chat bubbles depending on role
        st.markdown(msg["content"])  # Display the content of the message

############################################################
            # Persona Option#
############################################################

if st.session_state.persona is None:
    colA, col1, col2, col3, colB = st.columns([1,2,2,2,1])
    with col1:
        if st.button("Policyholder"):
            st.session_state.persona = "policyholder"
            st.session_state.messages.append({
                "role": "assistant",
                "content": "Hello, Policyholder! 👋 I'm here to help you step-by-step. Please tell me your situation or question, and I'll guide you in simple terms."
            })
            st.rerun()
    with col2:
        if st.button("Prospect"):
            st.session_state.persona = "prospect"
            st.session_state.messages.append({
                "role": "assistant",
                "content": "Hi, Prospect! 🚀 Ask me anything—I'll keep it short and sweet, with emojis if you like!"
            })
            st.rerun()
    with col3:
        if st.button("Broker"):
            st.session_state.persona = "broker"
            st.session_state.messages.append({
                "role": "assistant",
                "content": "Welcome, Broker. Please provide your inquiry or policy details. I'll respond with a professional and structured answer."
            })
            st.rerun()
else:
    st.caption(f"Active persona: **{st.session_state.persona}**")

############################################################
    # Handling new user input & response processing #
############################################################

if st.session_state.get("new_session_started"):
    st.success("✅ New conversation started.")
    del st.session_state["new_session_started"]

# When the app is not currently processing, show an enabled chat input.
if st.session_state.persona is None:
    st.chat_input("Please select a persona above to start chatting.", disabled=True)
elif not st.session_state.disabled:
    prompt = st.chat_input("Type your message...", disabled=False)  # Prompt for user input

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
            reply = process_question(st.session_state.last_user_message)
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
        st.session_state.messages = [{"role": "assistant",
        "content": (
            "Welcome to ProjectLens!\n\n"
            "Are you a **Policyholder**, **Prospect**, or **Broker**?\n\n"
            "You can select your role using the buttons below. This helps me tailor my responses to your needs!")
            }]
        save_message(st.session_state.session_id, "assistant", st.session_state.messages[0]["content"])

        st.session_state.messages_loaded = True
        st.session_state.disabled = False
        st.session_state.last_user_message = None
        st.session_state.new_session_started = True
        st.session_state.persona = None
        st.rerun()

