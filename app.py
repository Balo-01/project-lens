############################################################
# Imports #
############################################################

import streamlit as st

from config.config import LoggerConfig
from scripts.mvc.controllers.app_flow_controller import run_app_flow
from utils.logging_setup import get_loggers

logger_info, logger_error = get_loggers(LoggerConfig())


############################################################
# Page Configuration #
############################################################

st.set_page_config(page_title="Chatbot")
st.title("ProjectLens Chatbot")
run_app_flow(logger_info=logger_info)
