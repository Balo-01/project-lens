from langchain_community.chat_message_histories import ChatMessageHistory

from scripts.langchain_chatbot_script.config import (ModelConfig,
                                                     PromptConfig,
                                                     LoggerConfig)
from scripts.langchain_chatbot_script.logging_setup import get_logger
from scripts.langchain_chatbot_script.openai_client import (build_prompt,
                                                            build_llm)
from langchain_core.runnables import RunnableLambda
from langchain_core.prompt_values import ChatPromptValue
from langchain.schema import (AIMessage,
                              BaseMessage)


def _lc_to_oai(m: BaseMessage):
    role = {"human": "user", "ai": "assistant", "system": "system", "tool": "tool"}[m.type]
    return {"role": role, "content": m.content}
 
def create_chatbot(
    model: ModelConfig,
    prompt: PromptConfig,
    logger: LoggerConfig,
    oai: any
):
 
    logger = get_logger(logger)
 
    def openai_call(prompt_val: ChatPromptValue) -> AIMessage:
 
        msgs = [_lc_to_oai(m) for m in prompt_val.to_messages()]
        resp = oai.chat.completions.create(
            model="gpt-4o-mini",
            messages=msgs,
            temperature=0.2,
        )
        content = resp.choices[0].message.content or ""
        return AIMessage(content=content)
 
    try:
 
        client = RunnableLambda(openai_call)
 
        prompt_template = build_prompt(prompt)
        pipeline = prompt_template | client
        history = ChatMessageHistory()

        logger.info(
            "Chatbot created successfully with: "
            "model=%s, max_tokens=%s, temperature=%s, top_p=%s",
            model.model, model.max_tokens, model.temperature, model.top_p)

        def chat_with_chatbot(user_input: str):
            try:
                if not user_input or not user_input.strip():
                    raise ValueError(
                        "Providing an empty input is not supported.")

                user_input = user_input.strip()
                logger.info("Received user input: %s", user_input)

                span = 2 * prompt.memory_span
                trimmed = history.messages[-span:] if span else []

                output = pipeline.invoke({"user_input": user_input,
                                          "chat_history": trimmed})
                logger.info("Generated reply: %s", output.content.strip())

                history.add_user_message(user_input)
                history.add_ai_message(output.content)

                return {
                    "reply": output.content.strip(),
                    "settings": model
                }
            except Exception as chatError:
                logger.error("Prompt: %s | Settings: %s | Error: %s: %s",
                             user_input,
                             model,
                             chatError.__class__.__name__,
                             str(chatError), exc_info=True)
                return {
                    "reply": "Something went wrong in the conversation.",
                    "settings": model,
                    "error": f"{chatError.__class__.__name__}: {chatError}"
                }

        return chat_with_chatbot

    except Exception as factoryError:
        logger.error(
            "Failed to create chatbot | Settings: %s | Error: %s: %s",
            model,
            factoryError.__class__.__name__,
            str(factoryError), exc_info=True
        )

        def dead_chatbot(_: str, err=factoryError):
            return {
                "reply": "Chatbot creation failed, retry.",
                "settings": model,
                "error": f"{err.__class__.__name__}: {err}",
            }

        return dead_chatbot
