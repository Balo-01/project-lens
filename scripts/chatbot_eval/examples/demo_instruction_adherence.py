from pathlib import Path
import yaml
from chatbot_eval.metrics.instruction_adherence import InstructionAdherence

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
    items = load_yaml_section("eval_inputs.yaml", "instruction")
    for i, it in enumerate(items, 1):
        text = it["text"]
        threshold = float(it.get("threshold", 0.75))
        weights = it.get("weights", {})
        evaluator = InstructionAdherence(weights=weights, threshold=threshold)
        res = evaluator(text)
        print(f"[Instr {i}] Text: {text}\nScore: {res.score:.3f}  Passed: {res.passed}\n"
              f"Details: {res.extra}\n{'-'*60}")

if __name__ == "__main__":
    main()
