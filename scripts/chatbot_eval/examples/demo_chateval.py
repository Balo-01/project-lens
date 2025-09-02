from chatbot_eval.runner import ChatbotEval

prompt = "What is credit score?"
response = "A credit score is a numerical representation of a person's creditworthiness, based on their credit history."

result = ChatbotEval().evaluate(prompt, response)

print(result)