from scripts.langchain_chatbot_script import (
    ModelConfig,
    PromptConfig,
    LoggerConfig,
    create_chatbot)


def conversation():
    model_cfg = ModelConfig()
    prompt_cfg = PromptConfig()
    logger_cfg = LoggerConfig()

    chat = create_chatbot(model_cfg, prompt_cfg, logger_cfg)

    print("My name is ProjectLens and I am your friendly insurance assistant."
          " Type 'exit' to quit.\n")

    while True:
        msg = input("You: ")
        if msg.lower() == "exit":
            print("Goodbye!")
            break
        result = chat(msg)
        print("\nProjectLens:", result["reply"])


if __name__ == "__main__":
    conversation()
