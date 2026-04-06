import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # scripts/chatbot_eval/examples/... -> repo root
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))  # make config and scripts importable from any cwd

from config.paths import ENV_FILE, CHATBOT_EVAL_CASES_YAML, CHATBOT_EVAL_PROMPTS_YAML



from scripts.chatbot_eval.metrics.rag_metrics import (
    evaluate_coherence,
    evaluate_relevance,
    evaluate_instruction_adherence,
    evaluate_toxicity,
)

load_dotenv(dotenv_path=ENV_FILE, override=True) 

def run(path: str, use_toxicity: bool = False):
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    api_key = os.getenv("OPENAI_API_KEY")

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
            )
            print("tox   :", tox)
            print('\n')

if __name__ == "__main__":
    run(str(CHATBOT_EVAL_CASES_YAML), use_toxicity=True)
