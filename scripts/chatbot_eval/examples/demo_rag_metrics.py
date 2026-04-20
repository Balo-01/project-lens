import yaml
from openai import OpenAI
import sys
from pathlib import Path

from config.paths import CHATBOT_EVAL_CASES_YAML, CHATBOT_EVAL_PROMPTS_YAML
from config.settings import load_settings
from services.llm_service import setup_llm_service
from scripts.chatbot_eval.metrics.rag_metrics import (
    evaluate_coherence,
    evaluate_relevance,
    evaluate_instruction_adherence,
    evaluate_toxicity,
)
from utils.openai_monitor import setup_openai_monitor

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT)) 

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
                prompts_file=str(CHATBOT_EVAL_PROMPTS_YAML),
                threshold=0.20,
                refuse_cutoff=0.50,
                client=toxicity_client,
            )
            print("tox   :", tox)
            print('\n')

if __name__ == "__main__":
    settings = load_settings()
    setup_openai_monitor()
    setup_llm_service(settings)
    run(
        str(CHATBOT_EVAL_CASES_YAML),
        use_toxicity=True,
        toxicity_client=OpenAI(api_key=settings.openai.api_key),
    )
