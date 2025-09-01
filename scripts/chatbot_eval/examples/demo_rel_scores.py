import statistics
from chatbot_eval.metrics.relevance_g_eval import RelevanceGEval

def evaluate_multiple(prompt, response, runs=30, threshold=0.7):
    metric = RelevanceGEval(threshold=threshold)
    scores = []
    
    for _ in range(runs):
        result = metric(prompt, response)
        scores.append(result.score)
    
    avg = statistics.mean(scores)
    stdev = statistics.stdev(scores) if len(scores) > 1 else 0.0
    
    return {
        "avg_score": avg,
        "stdev": stdev,
        "min": min(scores),
        "max": max(scores),
        "all_scores": scores
    }

if __name__ == "__main__":
    prompt = "Who is Lionel Messi?"
    good_response = (
        "Messi is the greatest football player of all time. "
        "He was born in Argentina in 1987 and began his professional career with FC Barcelona. "
        "He also won the world cup with Argentina in 2022."
    )
    bad_response = "Messi is a golf player."
    
    print("GOOD response:")
    print(evaluate_multiple(prompt, good_response, runs=30))
    
    print("\nBAD response:")
    print(evaluate_multiple(prompt, bad_response, runs=30))
