
from chatbot_eval.examples import qa_gpt_direct, qa_gpt_rag

def merge_pairs(yaml_direct: str = "qa_direct.yaml", yaml_rag: str = "qa_rag.yaml") -> list[dict]:
    merged = []
    for pair in qa_gpt_direct.build_qa_pairs_direct(yaml_direct):
        merged.append({
            "id": f"{pair['id']}_direct",
            "prompt": pair["question"],
            "response": pair["answer"],
            "mode": "direct",
        })
    for pair in qa_gpt_rag.build_qa_pairs_rag(yaml_rag):
        merged.append({
            "id": f"{pair['id']}_rag",
            "prompt": pair["question"],
            "response": pair["answer"],
            "context": pair.get("context"),
            "mode": "rag",
        })
    return merged

if __name__ == "__main__":
    for p in merge_pairs("qa_direct.yaml", "qa_rag.yaml"):
        print(p)
