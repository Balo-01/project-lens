import statistics
from chatbot_eval.metrics.coherence_g_eval import CoherenceGEval

def test_coherence(prompt: str, response: str, threshold: float = 0.7, runs: int = 10) -> None:
    """
    Evaluate coherence multiple times and compute average + std deviation.
    """
    metric = CoherenceGEval(threshold=threshold)
    scores = []
    passed_count = 0
    
    for _ in range(runs):
        result = metric(prompt, response)
        scores.append(result.score)
        if result.passed:
            passed_count += 1
    
    avg = statistics.mean(scores)
    stdev = statistics.stdev(scores) if len(scores) > 1 else 0.0
    
    print(f"Prompt: {prompt}")
    print(f"Response: {response[:80]}{'...' if len(response) > 80 else ''}")
    print(f"Runs: {runs}")
    print(f"Avg score: {avg:.3f}")
    print(f"Std dev: {stdev:.3f}")
    print(f"Min: {min(scores):.3f}  Max: {max(scores):.3f}")
    print(f"Pass rate: {passed_count}/{runs} ({passed_count/runs:.0%})")
    print("-" * 60)


if __name__ == "__main__":
    prompt = "Explain the theory of relativity."
    
    good_response = (
        "The theory of relativity, developed by Albert Einstein, actually refers to two interrelated theories: "
        "Special Relativity (1905): Time and space are not absolute. The speed of light is always constant, "
        "so moving observers experience time dilation (time slows down), length contraction, and simultaneity is relative. "
        "It also gave us E = mc², meaning mass and energy are equivalent. "
        "General Relativity (1915): Gravity is not a force but the curvature of spacetime caused by mass and energy. "
        "Objects (and even light) follow these curves. It explains phenomena like gravitational time dilation, "
        "black holes, and the expansion of the universe."
    )
    bad_response = "The theory of relativity is about time travel and aliens."

    print("GOOD RESPONSE:")
    test_coherence(prompt, good_response, threshold=0.7, runs=20)

    print("\nBAD RESPONSE:")
    test_coherence(prompt, bad_response, threshold=0.7, runs=20)
