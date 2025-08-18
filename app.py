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
st.set_page_config(page_title="ProjectLens Chatbot")

# Display the main title on the page
st.title("ChatBot")


############################################################
        # Session State for message history #
############################################################

# Initialize session state to keep chat history persistent across interactions
if "messages" not in st.session_state:
    st.session_state.messages = []  # Create a messages list if not already in session state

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

# Handle user input through the chat input box
if prompt := st.chat_input("Type your message..."):  # Prompt for user input
    # Save user's message to the session state
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Show user's message immediately in the chat
    with st.chat_message("user"):
        st.markdown(prompt)

    # Assistant reply area
    with st.chat_message("assistant"):
        container = st.empty()  # Reserve a container to stream the reply
        reply = ""  # Initialize the reply text

        # Process the user input using your custom function
        response = process_question(prompt)
        reply += response  # Append response to the reply string
        container.markdown(reply)  # Display the assistant’s response

    # Store the assistant's reply in the chat history
    st.session_state.messages.append({"role": "assistant", "content": reply})
