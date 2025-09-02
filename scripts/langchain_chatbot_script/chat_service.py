from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import BaseMessage

def create_chatbot(api_key: str, config, question: str, logger, system_prompt: str = "", chat_history: list[BaseMessage] = []):
    try:
        model = init_chat_model(
            model=config.MODEL,
            model_provider=config.MODEL_PROVIDER,
            api_key=api_key
        )

        prompt_template = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder("chat_history"),
            ("user", "{user_input}")
        ])

        chain = prompt_template | model

        output = chain.invoke({
            "user_input": question,
            "chat_history": chat_history
        })

        return output

    except Exception as chatError:
        logger.error("Prompt: %s | Settings: %s | Error: %s: %s",
                     question,
                     config,
                     chatError.__class__.__name__,
                     str(chatError), exc_info=True)
        return "Something went wrong in the conversation."
