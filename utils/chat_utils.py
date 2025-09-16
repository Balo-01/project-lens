from __future__ import annotations

import os
import streamlit as st
import json, re
from logging import Logger
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from typing import Union, Optional, Dict

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import BaseMessage
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel

from utils.prompt_router import check_question_domain
from utils.tone_checker import check_answer_tone
from utils.prompt_utils import Persona


from utils.logging_setup import get_loggers
from config.config import ModelConfig, LoggerConfig

from utils.guardrails_utils import guardrails_check_output, guardrails_check_input

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

def answer_question(question: str, model: Union[BaseChatModel, OpenAI], system_prompt: str="", messages: list[BaseMessage] = []) -> str:
    """
        Processes a user question using the selected model and system prompt, returning the chatbot's reply.

        Args:
            question (str): The user's input question.
            model: The model instance to use for generating a response.
            system_prompt (str): The system prompt to guide the model's behavior.
            messages (list): The chat history messages.

        Returns:
            str: The chatbot's reply to the question.
    """
    logger_info, logger_error = get_loggers(LoggerConfig())

    try:

        if ModelConfig.OPTION == "VANILLA":
            result = run_chat(ModelConfig, model, logger_info, logger_error, question, system_prompt, messages)
            return result["content"]

        result = run_chat_langchain(ModelConfig, model, logger_info, logger_error, question, system_prompt, messages)
        return result['content']
    
    except Exception as e:
        logger_error.error("Error processing question: %s", str(e), exc_info=True)
        return "An error occurred while processing your question."
    
def process_question(question: str, models: dict, system_prompt: str="", messages: list[BaseMessage] = []) -> str:
    # 1. Check if the question is related to insurance domain
    domain_check_response = check_question_domain(models.get('low_temp'), question, messages, answer_function=answer_question)
    # 2. If not NO, answer the question using the model and system prompt
    if domain_check_response.lower() == "no":
        return "I'm sorry, I can only answer questions related to insurance."
    return answer_question(question, models.get('basic'), system_prompt, messages)

def init_chatbot(mcnf: ModelConfig = ModelConfig, place: str ="basic") -> Union[BaseChatModel, OpenAI]:
    """
        Initializes and stores a chatbot model in the Streamlit session state.

        Args:
            mcnf (ModelConfig, optional): The model configuration to use.
            place (str, optional): The key under which to store the model. 
                If '' - it will not save in st.session_state.

        Returns:
            None
        """
    print("Initializing chatbot with option:", mcnf.OPTION)

    if mcnf.OPTION == "VANILLA":
        model = OpenAI(api_key=OPENAI_API_KEY)
        model.temperature = mcnf.TEMPERATURE
        model.max_tokens = mcnf.MAX_TOKENS
        model.top_p = mcnf.TOP_P
        model.model_name = mcnf.MODEL

    else:
        model = init_chat_model(
            model=mcnf.MODEL,
            model_provider=mcnf.MODEL_PROVIDER,
            api_key=OPENAI_API_KEY,
            temperature=mcnf.TEMPERATURE,
            max_tokens=mcnf.MAX_TOKENS,
            top_p=mcnf.TOP_P,  
        )

    if place != '':
    # if we do not want to store the model, but just to use
        if "models" not in st.session_state:
            st.session_state.models= {
                place: model
            }
        else:
            st.session_state.models[place] = model

    return model

def run_chat_langchain(
        config: ModelConfig, 
        model: BaseChatModel, 
        logger_info: Logger,
        logger_error: Logger,
        question: str,
        system_prompt: str = "", 
        chat_history: list[BaseMessage] = []) -> dict:
    """
        Runs a chat interaction using LangChain and NeMo guardrails for input and output safety, returns the model's output.

        Args:
            config: The model configuration object.
            question (str): The user's input question.
            logger_info: The logger instance for logging info events.
            logger_error: The logger instance for logging error events.
            model: The LangChain model instance.
            system_prompt (str, optional): The system prompt for the model.
            chat_history (list[BaseMessage], optional): The chat history messages.

        Returns:
            dict: A dictionary with keys 'content' (str) and 'error' (str or None).
        """
    try:
        logger_info.info("Starting chat call using LangChain.")

        blocked, sanitized_question = guardrails_check_input(
            question, 
            logger_info, 
            lambda: _attempt_input_redirect_langchain(model, system_prompt, question, logger_info),
            config
        )
        if blocked:
            return {"content": sanitized_question}

        prompt_template = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder("chat_history"),
            ("user", "{user_input}")
        ])
        logger_info.info("Prompt template created.")

        chain = prompt_template | model
        logger_info.info("Chain constructed with model.")

        output = chain.invoke({
            "user_input": sanitized_question,
            "chat_history": chat_history
        })
        logger_info.info("Model executed, raw output received.")

        output = getattr(output, "content", output)

        is_blocked, fallback_out = guardrails_check_output(sanitized_question, output, logger_info)
        if is_blocked:
            return {"content": fallback_out or getattr(ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that.")}

        return {"content": output}

    except Exception as chatError:
        logger_error.error("Prompt: %s | Settings: %s | Error: %s: %s",
                     question,
                     config,
                     chatError.__class__.__name__,
                     str(chatError), exc_info=True)
        return {"content":"Something went wrong in the conversation."}

def run_chat(
        config: ModelConfig, 
        model: OpenAI, 
        logger_info: Logger, 
        logger_error: Logger, 
        question: str, 
        system_prompt: str = "", 
        messages: list[BaseMessage] = []) -> dict:
    """ 
    Runs a chat interaction using OpenAI vanilla and NeMo guardrails for input and output safety, returns the model's output.

    Args:
        config: The model configuration object.
        question (str): The user's input question.
        logger_info: The logger instance for logging info events.
        logger_error: The logger instance for logging error events.
        model: The OpenAI model instance.
        system_prompt (str, optional): The system prompt for the model.
        chat_history (list[BaseMessage], optional): The chat history messages.

    Returns:
        dict: A dictionary with keys 'content' (str) and 'error' (str or None).
    """
    try:
        logger_info.info("Starting chat call using Vanilla OpenAI.")

        blocked, sanitized_question = guardrails_check_input(
            question, 
            logger_info, 
            lambda: _attempt_input_redirect_openai(model, system_prompt, question, logger_info),
            config
        )

        if blocked:
            return {"content": sanitized_question}

        response = model.responses.create(
            model = model.model_name,
            input = [{"role": "system", "content": system_prompt}] + messages + [{"role": "user", "content": sanitized_question}],
            temperature = model.temperature,
            max_output_tokens = model.max_tokens,
            top_p = model.top_p,
        )

        is_blocked, fallback_out = guardrails_check_output(sanitized_question, response.output_text, logger_info)
        if is_blocked:
            return {"content": fallback_out or getattr(ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that.")}

        # Log successful interaction
        logger_info.info(
            "Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s | Reply: %s",
            question, model.model_name, model.temperature, model.max_tokens,
            model.top_p, response.output_text
        )

        return {"content": response.output_text}

    except OpenAIError as e:
        # API-specific error (like invalid key or wrong model)
        logger_error.error("OpenAIError - Prompt: %s | Error: %s", question, str(e))
        return {"content": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except Exception as e:
        # Catch any other errors (network, runtime, etc.)
        logger_error.exception("Unexpected error during request: %s", question)
        return {"content": " An unexpected error occurred.", "error": str(e)}
    
REWRITE_INSTRUCTIONS = (
    "You are ProjectLens, an insurance assistant. The user's message may be out of scope. "
    "Your job is to rewrite the user's message so that it fits within insurance topics. (coverage, claims, billing, policy documents, quotes, "
    "Lloyd's/reinsurance/underwriting)"
    "If you cannot rewrite it to fit within insurance topics, then respond with a brief, friendly message that either (a) asks a clarifying question "
    "or (b) politely decline and list relevant insurance topics "
    "you can help with. Never answer non-insurance requests. Keep it to 1–2 sentences."
)

def _attempt_input_redirect_langchain(
    model: BaseChatModel,
    system_prompt: str,
    user_text: str,
    logger: Logger,
) -> str:
    """
        Attempts a single **input redirect** using the LangChain model.

        Produces a short, friendly assistant **reply** that brings the user
        back into the insurance scope: either ask a clarifying question or
        politely decline and list relevant insurance topics. Never answer the
        out-of-scope request itself.

        Args:
            model (BaseChatModel): LangChain chat model to invoke.
            system_prompt (str): Base system prompt for your assistant.
            user_text (str): Original user message (blocked as S24).
            logger (Logger): Logger for audit/debug messages.

        Returns:
            str: Redirect reply; empty string on failure.
    """
    try:
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             (system_prompt or "") + REWRITE_INSTRUCTIONS
            ),
            ("user", "User message:\n{ux}\n\nReturn the assistant reply only."),
        ])
        chain = prompt | model
        out = chain.invoke({"ux": user_text})
        return (getattr(out, "content", out) or "").strip()
    except Exception as e:
        logger.info("Input redirect (LangChain) failed: %s", e)
        return ""


def _attempt_input_redirect_openai(
    client: OpenAI,
    system_prompt: str,
    user_text: str,
    logger: Logger,
) -> str:
    """
        Attempts a single **input redirect** using the OpenAI Responses API.

        Produces a short, friendly assistant **reply** that keeps the conversation
        within insurance scope (clarify or decline with guidance). Never answer the
        out-of-scope request itself.

        Args:
            client (OpenAI): Initialized OpenAI client.
            system_prompt (str): Base system prompt for your assistant.
            user_text (str): Original user message (blocked as S24).
            logger (Logger): Logger for audit/debug messages.

        Returns:
            str: Redirect reply; empty string on failure.
    """
    try:
        resp = client.responses.create(
            model=ModelConfig.MODEL,
            input=[
                {"role": "system",
                 "content": (system_prompt or "") + REWRITE_INSTRUCTIONS},
                {"role": "user",
                 "content": f"User message:\n{user_text}\n\nReturn the assistant reply only."},
            ],
            temperature=0.2,
            max_output_tokens=200,
        )
        return (resp.output_text or "").strip()
    except Exception as e:
        logger.info("Input redirect (OpenAI) failed: %s", e)
        return ""

def check_tone(
        reply: str,
        models: dict,
        persona: Persona | None,
        messages: list[BaseMessage] = [],
    )-> str:
    """
    LLM-based tone check of assistan's reply

    -verify if the reply respects the rules of current voice
    -logs tone fails
    -return the "YES" or "NO" and the rules that weren't respected

    """
    active_persona = persona
    verdict = check_answer_tone(
        model=models.get("low_temp"),
        persona=active_persona,
        answer_text=reply,
        messages=messages,
        answer_function=answer_question,
    )

    try:
        logger_info, _ = get_loggers(LoggerConfig())
        if str(verdict).upper().startswith("NO"):
            logger_info.info("tone_fail | persona=%s | verdict=%s", active_persona.value, str(verdict)[:300])
        else:
            logger_info.info("tone_pass | persona=%s", active_persona.value)
    except Exception:
        pass
    
    return verdict


# Change persona feature
import json, re
from typing import Optional, Dict
from langchain_core.prompts import ChatPromptTemplate
from openai import OpenAI
from utils.prompt_utils import Persona

_SWITCH_VERBS = r"(?:switch|change|set|be|act|talk|reply|respond|speak|use)"
_STOP_VERBS   = r"(?:stop|no more|don['’]t|do not|drop|quit)"
_ROLE         = r"(?:broker|prospect|policyholder)"
# Common aliases (expand as needed)
_ALIAS_MAP = {
    "broker": ["broker", "agent", "producer"],
    "prospect": ["prospect", "lead", "potential customer", "potential client"],
    "policyholder": ["policyholder", "insured", "customer"],
}
_ALIAS_FLAT = {alias: key for key, vals in _ALIAS_MAP.items() for alias in vals}

def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()

def _extract_by_rules(text: str) -> Optional[Dict]:
    """
    Try to deterministically detect a persona directive with regex, and also
    return the residual text (the user question without the directive).
    """
    t = text.lower()
    # 1) Explicit "switch/change/act/be/talk/respond ... as/to <role>"
    pat_target = re.compile(
        rf"\b{_SWITCH_VERBS}\b.*?\b(as|to|like|with|in)\b.*?\b({_ROLE})\b(?:\s+(?:persona|role|voice))?",
        re.I
    )
    m = pat_target.search(t)
    if m:
        role = m.group(2).lower()
        role = _ALIAS_FLAT.get(role, role)
        residual = _clean(re.sub(pat_target, "", t, count=1))
        return {
            "should_switch": True,
            "target_persona": role,
            "needs_clarification": False,
            "residual_user_text": residual,
            "reason": "rule:explicit_switch",
            "clarifying_question": ""
        }

    # 2) Negative directive: "stop/no more broker"
    pat_stop = re.compile(
        rf"\b{_STOP_VERBS}\b.*?\b({_ROLE})\b(?:\s+(?:persona|role|voice))?",
        re.I
    )
    m = pat_stop.search(t)
    if m:
        # No target given → needs clarification
        residual = _clean(re.sub(pat_stop, "", t, count=1))
        return {
            "should_switch": True,
            "target_persona": None,
            "needs_clarification": True,
            "residual_user_text": residual,
            "reason": "rule:stop_without_target",
            "clarifying_question": "Which persona should I switch to: Policyholder or Prospect?"
        }

    # 3) Softer: "use the <role> persona/voice"
    pat_use = re.compile(
        rf"\b{_SWITCH_VERBS}\b.*?\b({_ROLE})\b(?:\s+(?:persona|role|voice))?",
        re.I
    )
    m = pat_use.search(t)
    if m:
        role = _ALIAS_FLAT.get(m.group(1).lower(), m.group(1).lower())
        residual = _clean(re.sub(pat_use, "", t, count=1))
        return {
            "should_switch": True,
            "target_persona": role,
            "needs_clarification": False,
            "residual_user_text": residual,
            "reason": "rule:use_role",
            "clarifying_question": ""
        }

    return None  # No clear directive

def detect_persona_change(
    question: str,
    models: dict,
    messages: list = [],   # keep, but we will not use it to avoid history leakage
    current_persona: Optional[Persona] = None,
) -> dict:
    """
    Deterministic, rule-first router with a zero-temp LLM fallback that returns strict JSON.
    """
    # 0) Rule-first path (no sampling, no history)
    ruled = _extract_by_rules(question or "")
    if ruled:
        return ruled

    # 1) LLM fallback (temperature=0, no chat history, strict JSON)
    system = (
        "You are a JSON-only intent classifier.\n"
        "Decide if the user is asking to change the assistant's persona/voice.\n"
        "Valid personas: policyholder, prospect, broker.\n"
        "Return ONLY JSON with keys: should_switch(bool), target_persona(str|null), "
        "needs_clarification(bool), residual_user_text(str), reason(str), clarifying_question(str). "
        "If they say 'stop being X' without naming the new persona, set needs_clarification=true "
        "and target_persona=null.\n"
        "Remove any persona directive words from residual_user_text."
    )
    user = (
        f"Current persona: {getattr(current_persona, 'value', None)}\n"
        f"Latest user message:\n{question}\n"
        "Respond with JSON only."
    )

    # Prefer a deterministic, direct call (avoid the app's guardrails/history in answer_question)
    model = models.get("low_temp")
    try:
        # VANILLA OpenAI client path
        if isinstance(model, OpenAI):
            resp = model.responses.create(
                model=model.model_name,
                input=[{"role": "system", "content": system},
                       {"role": "user", "content": user}],
                temperature=0,            # ← determinstic
                top_p=1,
                max_output_tokens=200,
                response_format={"type": "json_object"},
                # seed=0,  # uncomment if your provider supports seeds for reproducibility
            )
            data = json.loads(resp.output_text)
            # Ensure residual_user_text is present
            data["residual_user_text"] = _clean(data.get("residual_user_text") or question)
            return data

        # LangChain model path (bind deterministic params; do not pass history)
        prompt = ChatPromptTemplate.from_messages([
            ("system", system),
            ("user", "{ux}")
        ])
        deterministic = model.bind(temperature=0, top_p=1)
        out = (prompt | deterministic).invoke({"ux": user})
        text = getattr(out, "content", out)
        data = json.loads(text)
        data["residual_user_text"] = _clean(data.get("residual_user_text") or question)
        return data

    except Exception:
        # Parsing or provider issues → safe default: no switch
        return {
            "should_switch": False,
            "target_persona": None,
            "needs_clarification": False,
            "residual_user_text": question,
            "reason": "fallback:no_parse",
            "clarifying_question": ""
        }
