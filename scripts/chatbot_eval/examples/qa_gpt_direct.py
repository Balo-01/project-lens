# qa_gpt_direct.py
from __future__ import annotations
from typing import List, Dict
from openai import OpenAI
import yaml  

client = OpenAI()

def load_yaml(yaml_path: str) -> dict:
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

def get_direct_answer(prompt: str, model: str = "gpt-4o-mini") -> str:
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful, concise assistant."},
            {"role": "user", "content": prompt},
        ],
        temperature=0  
    )
    return resp.choices[0].message.content

def build_qa_pairs_direct(yaml_path: str = "qa_direct.yaml") -> List[Dict]:
    cfg = load_yaml(yaml_path)
    questions: List[Dict] = cfg.get("questions", [])
    if not questions:
        raise ValueError("No 'questions' found in YAML.")
    
    qa_pairs: List[Dict] = []
    for q in questions:
        qid = q["id"]
        prompt = q["prompt"]
        answer = get_direct_answer(prompt)
        qa_pairs.append({"id": qid, "question": prompt, "answer": answer})
    return qa_pairs

if __name__ == "__main__":
    pairs = build_qa_pairs_direct("qa_direct.yaml")
    for p in pairs:
        print(f"[{p['id']}] Q: {p['question']}\nA: {p['answer']}\n{'-'*60}")
