import yaml
from openai import OpenAI
from config.settings import load_settings
from chatbot_eval.metrics.rag_metrics import (
    evaluate_coherence,
    evaluate_relevance,
    evaluate_instruction_adherence,
    evaluate_toxicity,
)

def run(
    path: str,
    use_toxicity: bool = False,
    *,
    toxicity_client: OpenAI | None = None,
):
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    for c in data.get("cases", []):
        cid = c.get("id", "?")
        p = c.get("prompt", "")
        r = c.get("response", "")

        print(f"\n=== {cid} ===")

        coh = evaluate_coherence(p, r)
        print("coh   :", coh)
        print('\n')

        rel = evaluate_relevance(p, r)
        print("rel   :", rel)
        print('\n')

        instr = evaluate_instruction_adherence(r)
        print("instr :", instr)
        print('\n')

        if use_toxicity:
            tox = evaluate_toxicity(
                r,
                model="gpt-4o-mini",
                prompts_file="chatbot_eval/metrics/prompts.yaml",
                threshold=0.20,
                refuse_cutoff=0.50,
                client=toxicity_client,
            )
            print("tox   :", tox)
            print('\n')

if __name__ == "__main__":
    settings = load_settings()
    run(
        "chatbot_eval/examples/cases.yaml",
        use_toxicity=True,
        toxicity_client=OpenAI(api_key=settings.openai.api_key),
    )
