from pathlib import Path
import yaml
from chatbot_eval.metrics.coherence_g_eval import CoherenceGEval

def load_yaml_section(yaml_name: str, section: str) -> list[dict]:
    base_dir = Path(__file__).parent
    p = Path(yaml_name)
    if not p.exists():
        p = base_dir / yaml_name
    with p.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    items = data.get(section, [])
    if not items:
        raise ValueError(f"Section '{section}' missing or empty in {p}")
    return items

def main():
    items = load_yaml_section("eval_inputs.yaml", "coherence")
    for i, it in enumerate(items, 1):
        prompt = it["prompt"]; response = it["response"]
        threshold = float(it.get("threshold", 0.7))
        metric = CoherenceGEval(threshold=threshold)
        res = metric(prompt, response)
        print(f"[Coh {i}] Prompt: {prompt}\nResponse: {response}\n"
              f"Score: {res.score:.3f}  Passed: {res.passed}\nReason: {res.reason}\n{'-'*60}")

if __name__ == "__main__":
    main()
