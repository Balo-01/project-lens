############################################################
# Imports #
############################################################

import streamlit as st

from scripts.mvc.controllers.app_flow_controller import run_app_flow


############################################################
# Page Configuration #
############################################################

st.set_page_config(page_title="Chatbot")
st.title("ProjectLens Chatbot")
run_app_flow()
