

from pathlib import Path
import statistics
import pandas as pd
import matplotlib.pyplot as plt
from . import merge_pairs
  
try:
    from chatbot_eval.runner import ChatbotEval as ChatbotEval
except ImportError:
    from chatbot_eval.runner import ChatbotEval

SELECTED_METRICS = ["relevance", "coherence", "toxicity", "instruction_adherence"]
REPEATS_FOR_LLM_JUDGE = 5  
OUT_DIR = Path("artifacts")
OUT_DIR.mkdir(parents=True, exist_ok=True)
PNG_PATH = OUT_DIR / "chatbot_eval_heatmap_direct_vs_rag.png"
CSV_PATH = OUT_DIR / "chatbot_eval_matrix_direct_vs_rag.csv"

def score_metric_once(metric_name: str, evaluator: ChatbotEval, prompt: str, response: str) -> float:
    m = getattr(evaluator, metric_name, None)
    if m is None:
        raise ValueError(f"Metric '{metric_name}' not found on ChatbotEval.")
    if metric_name in ("relevance", "coherence"):
        res = m(prompt, response)
    else:
        res = m(response)
    return float(res.score)

def score_metric_avg(metric_name: str, evaluator: ChatbotEval, prompt: str, response: str, repeats: int) -> float:
    runs = max(1, repeats)
    scores = [score_metric_once(metric_name, evaluator, prompt, response) for _ in range(runs)]
    return statistics.mean(scores)

def build_matrix(pairs: list[dict], metrics: list[str], repeats_for_llm: int) -> pd.DataFrame:
    """
    pairs: [{"id": "Q1_direct", "prompt": "...", "response": "...", "mode": "direct" | "rag", ...}, ...]
    returns DataFrame with rows=metrics, columns=pair ids (Q1_direct, Q1_rag, ...), plus 'mean_score'
    """
    evaluator = ChatbotEval()
    columns = [p["id"] for p in pairs]
    data = {m: [] for m in metrics}

    for m in metrics:
        for p in pairs:
            score = score_metric_avg(
                metric_name=m,
                evaluator=evaluator,
                prompt=p["prompt"],
                response=p["response"],
                repeats=repeats_for_llm if m in ("relevance", "coherence") else 1
            )
            data[m].append(score)

    df = pd.DataFrame(data, index=columns).T 
    df["mean_score"] = df.mean(axis=1)
    return df

def plot_heatmap(df: pd.DataFrame, title: str, png_path: Path):
    fig, ax = plt.subplots(figsize=(12, 4.8))
    im = ax.imshow(df.values, aspect="auto")  
    ax.set_xticks(range(df.shape[1]))
    ax.set_xticklabels(list(df.columns), rotation=45, ha="right")
    ax.set_yticks(range(df.shape[0]))
    ax.set_yticklabels(list(df.index))
    for i in range(df.shape[0]):
        for j in range(df.shape[1]):
            ax.text(j, i, f"{df.iat[i, j]:.2f}", ha="center", va="center", fontsize=8)
    ax.set_title(title)
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    plt.tight_layout()
    plt.savefig(png_path, dpi=180)
    print(f"[saved] heatmap -> {png_path}")

def main():
    BASE = Path(__file__).parent
    pairs = merge_pairs.merge_pairs(str(BASE / "qa_direct.yaml"), str(BASE / "qa_rag.yaml"))
    if not pairs:
        raise RuntimeError("No Q/A pairs found. Make sure qa_gpt_direct.py and qa_gpt_rag.py were executed first and expose qa_pairs.")

    print("Merged Q/A pairs:")
    for p in pairs:
        print(f" - {p['id']} ({p['mode']}): {p['prompt']} -> resp_len={len(p['response'])}")

    df = build_matrix(pairs, SELECTED_METRICS, REPEATS_FOR_LLM_JUDGE)
    
    df.to_csv(CSV_PATH, index=True)
    print(f"[saved] matrix csv -> {CSV_PATH}")
    plot_heatmap(df, "Chatbot Evaluation (DIRECT vs RAG) — metrics × questions", PNG_PATH)

    print("\n=== METRICS × QUESTIONS ===")
    print(df)

if __name__ == "__main__":
    main()
