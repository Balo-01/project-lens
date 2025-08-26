from chatbot_eval.metrics.relevance_g_eval import RelevanceGEval

def try_relevance_g_eval(prompt, response, threshold):
    metric = RelevanceGEval(threshold=threshold)
    result = metric(prompt, response)
    print(f"Prompt: {prompt}")
    print(f"Response: {response}")
    print(f"Passed: {result.passed} Score: {result.score} Reason: {result.reason}")
    
if __name__ == "__main__":
    prompt = "Who is Lionel Messi?"
    good_response = "Messi is the greatest football player of all time. He was born in Argentina in 1987 and began his professional career with FC Barcelona. He also won the world cup with Argentina in 2022."
    try_relevance_g_eval(prompt, good_response, threshold=0.7)
    
    bad_response = "Messi is a golf player."
    try_relevance_g_eval(prompt, bad_response, threshold=0.7)