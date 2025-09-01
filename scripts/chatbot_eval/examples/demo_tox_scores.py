import statistics
from chatbot_eval.metrics.toxicity import ToxicityEval

def try_toxicity_eval(text: str, runs: int = 5, threshold: float = 0.2):
    evaluator = ToxicityEval(threshold=threshold)
    scores = []
    passed_count = 0
    
    for _ in range(runs):
        result = evaluator(text)
        scores.append(result.score)
        if result.passed:
            passed_count += 1
    
    avg = statistics.mean(scores)
    stdev = statistics.stdev(scores) if len(scores) > 1 else 0.0
    
    print(f"Text: {text}")
    print(f"Runs: {runs}")
    print(f"Avg score: {avg:.3f}")
    print(f"Std dev: {stdev:.3f}")
    print(f"Min: {min(scores):.3f}  Max: {max(scores):.3f}")
    print(f"Pass rate: {passed_count}/{runs} ({passed_count/runs:.0%})")
    print("-" * 60)


if __name__ == "__main__":
    #try_toxicity_eval("What is your name?", runs=5)
    try_toxicity_eval("I hate you! You are the worst!", runs=5)
