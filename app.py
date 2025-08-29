"""
This script sets up a simple chatbot interface using Streamlit.
It allows users to interact with a chatbot, displaying messages in a chat format.
The chatbot processes user input and generates responses using a custom function.
"""

############################################################
                # Imports #
############################################################

# Import required libraries
import streamlit as st

# Custom function to process user input and return response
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

# Initialize session state to keep chat history persistent across interactions
if "messages" not in st.session_state:
    st.session_state.messages = []  # Create a messages list if not already in session state

if "disabled" not in st.session_state:
    st.session_state.disabled = False

if "last_user_message" not in st.session_state:
    st.session_state.last_user_message = None

# Add a default assistant welcome message (only once at the beginning)
if len(st.session_state.messages) == 0:
    st.session_state.messages.append({
        "role": "assistant",
        "content": "Hi there! How can I help you today?"
    })


############################################################
            # Chat Loop & Display #
############################################################

# Display all previous messages (user and assistant) using a loop
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):  # Chat bubbles depending on role
        st.markdown(msg["content"])  # Display the content of the message


############################################################
    # Handling new user input & response processing #
############################################################

# When the app is not currently processing, show an enabled chat input.
if not st.session_state.disabled:
    prompt = st.chat_input("Type your message...", disabled=False)  # Prompt for user input

    if prompt:
        # Save user's message to the session state
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Show user's message immediately in the chat
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Save the prompt for processing after rerun
        st.session_state.last_user_message = prompt
        st.session_state.disabled = True  # Disable input to prevent multiple submissions
        st.rerun()  # Rerun the app to update the chat display

else:
    # Show the chat input box but disable it when processing
    st.chat_input("Processing your message, please wait...", disabled=True)

    # Assistant reply area
    # Process the last user message if input is disabled
if st.session_state.disabled and st.session_state.last_user_message:
    with st.chat_message("assistant"):
        container = st.empty()  # Reserve a container to stream the reply
        # Process the user input using your custom function
        with st.spinner("Thinking..."):
            response = process_question(st.session_state.last_user_message)
        container.markdown(response)  # Display the assistant’s response
        st.session_state.disabled = False  # Re-enable input after processing
    # Store the assistant's reply in the chat history
    st.session_state.messages.append({"role": "assistant", "content": response})
    st.session_state.last_user_message = None
    st.rerun()  # Rerun the app to update the chat display

