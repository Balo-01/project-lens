from chatbot_eval.runner import ChatbotEval

prompt = "What color is the sky?"
response = "The sky is blue."

result = ChatbotEval().evaluate(prompt, response)

print(result)