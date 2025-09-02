from __future__ import annotations
from typing import Tuple, List, Dict
from openai import OpenAI
import yaml  
client = OpenAI()

def load_yaml(yaml_path: str) -> dict:
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

def retrieve_context(query: str, docs: List[str]) -> str:
    scores = [(doc, sum(1 for w in query.lower().split() if w in doc.lower())) for doc in docs]
    best_doc, _ = max(scores, key=lambda x: x[1])
    return best_doc

def get_rag_answer(prompt: str, context: str, model: str = "gpt-4o-mini") -> str:
    rag_prompt = (
        "Answer the question using ONLY the context provided. "
        "If the answer isn't in the context, say you don't know.\n\n"
        f"Context: {context}\n\nQuestion: {prompt}"
    )
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a finance assistant using retrieved knowledge."},
            {"role": "user", "content": rag_prompt},
        ],
        temperature=0,
    )
    return resp.choices[0].message.content

def build_qa_pairs_rag(yaml_path: str = "qa_rag.yaml") -> List[Dict]:
    cfg = load_yaml(yaml_path)
    documents: List[str] = cfg.get("documents", [])
    questions: List[Dict] = cfg.get("questions", [])
    if not documents:
        raise ValueError("No 'documents' found in YAML.")
    if not questions:
        raise ValueError("No 'questions' found in YAML.")

    qa_pairs: List[Dict] = []
    for q in questions:
        qid = q["id"]
        prompt = q["prompt"]
        context = retrieve_context(prompt, documents)
        answer = get_rag_answer(prompt, context)
        qa_pairs.append(
            {"id": qid, "question": prompt, "context": context, "answer": answer}
        )
    return qa_pairs

if __name__ == "__main__":
    pairs = build_qa_pairs_rag("qa_rag.yaml")
    for p in pairs:
        print(f"[{p['id']}] Q: {p['question']}\nContext: {p['context']}\nA: {p['answer']}\n{'-'*60}")
