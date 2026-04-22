import streamlit as st

from config.config import LowTempModelConfig
from config.paths import POLICY_SOURCE_PDF
from config.settings import SettingsError, load_settings
from scripts.backend import setup_history_backend
from scripts.langgraph.travel_claims_agent.helpers import configure_claims_agent
from services.llm_service import setup_llm_service
from scripts.vector_store.database import Database
from utils.chat_utils import init_chatbot
from utils.openai_monitor import setup_openai_monitor
from utils.policy_setup import policy_prompt_builder
from utils.prompt_utils import (
    Domain,
    Persona,
    Tone,
    generate_system_prompt,
)


def initialize_app_services() -> None:
    setup_openai_monitor()
    setup_history_backend()

    settings = st.session_state.get("settings")
    if settings is None:
        try:
            settings = load_settings()
        except SettingsError as exc:
            if "OPENAI_API_KEY" in str(exc):
                st.session_state.settings = None
                st.session_state.chat_available = False
                st.session_state.startup_warning = (
                    "OPENAI_API_KEY is not configured. The app is running in UI-only mode and chat is disabled."
                )
                return
            raise

        st.session_state.settings = settings

    st.session_state.chat_available = True
    st.session_state.startup_warning = None
    setup_llm_service(settings)
    Database.configure(settings.database)
    configure_claims_agent(settings)


def ensure_system_prompt() -> None:
    if "system_prompt" in st.session_state:
        return

    main_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=Tone.GENERAL_TONE_PROMPT,
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )
    policy_prompt = policy_prompt_builder(
        pdf_paths=[POLICY_SOURCE_PDF],
        max_pages=None,
        size_cap_mb=80,
        clean=True,
        band_lines=3,
    )
    st.session_state.system_prompt = main_prompt + "\n\n" + policy_prompt


def ensure_models() -> None:
    if "models" not in st.session_state:
        st.session_state.models = {}

    settings = st.session_state.get("settings")
    if (
        not st.session_state.get("chat_available", True)
        or settings is None
        or st.session_state.models
    ):
        return

    api_key = settings.openai.api_key
    init_chatbot(place="basic", api_key=api_key)
    init_chatbot(mcnf=LowTempModelConfig(), place="low_temp", api_key=api_key)
