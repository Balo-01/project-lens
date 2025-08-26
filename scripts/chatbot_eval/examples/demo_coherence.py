from chatbot_eval.metrics.coherence_g_eval import CoherenceGEval

def test_coherence(prompt: str, threshold: float,  response: str) -> None:
    metric = CoherenceGEval(threshold=threshold)
    result = metric(prompt, response)
    print(f"Prompt: {prompt}")
    print(f"Response: {response}")
    print(f"Passed: {result.passed} Score: {result.score} Reason: {result.reason}")
    
if __name__ == "__main__":
    prompt = "Explain the theory of relativity."
    good_response = "The theory of relativity, developed by Albert Einstein, actually refers to two interrelated theories: Special Relativity (1905):\n    Time and space are not absolute. The speed of light is always constant, so moving observers experience time dilation (time slows down), length contraction (objects shrink along motion), and simultaneity is relative. It also gave us E = mc², meaning mass and energy are equivalent.\nGeneral Relativity (1915):\n    Gravity is not a force but the curvature of spacetime caused by mass and energy. Objects (and even light) follow these curves. It explains phenomena like gravitational time dilation, black holes, and the expansion of the universe."
    test_coherence(prompt, threshold=0.7, response=good_response)

    bad_response = "The theory of relativity is about time travel and aliens."
    test_coherence(prompt, threshold=0.7, response=bad_response)
