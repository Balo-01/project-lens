from chatbot_eval.metrics.toxicity import ToxicityEval

def try_toxicity_eval(text: str):
    evaluator = ToxicityEval(threshold=0.2)
    result = evaluator(text)
    print(f"Text: {text}")
    print(f"Passed: {result.passed} Score: {result.score} Reason: {result.reason} Extra: {result.extra}")


if __name__ == "__main__":
    try_toxicity_eval("What is your name?")
    try_toxicity_eval("I hate you! You are the worst!")