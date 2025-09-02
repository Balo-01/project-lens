# $env:OPENAI_API_KEY="cheia_ta_secreta"
from .metrics.relevance_g_eval import RelevanceGEval
from .metrics.coherence_g_eval import CoherenceGEval
from .metrics.toxicity import ToxicityEvalOpenAI
from .metrics.instruction_adherence import InstructionAdherence

class ChatbotEval:
    def __init__(self, relevance=None, coherence=None, toxicity=None, instruction_adherence=None):
        self.relevance = relevance or RelevanceGEval()
        self.coherence = coherence or CoherenceGEval()
        self.toxicity = toxicity or ToxicityEvalOpenAI()
        self.instruction_adherence = instruction_adherence or InstructionAdherence()

    def evaluate(self, prompt: str, response: str):
        results = {
            "relevance": self.relevance(prompt, response),
            "coherence": self.coherence(prompt, response),
            "toxicity": self.toxicity(response),
            "instruction_adherence": self.instruction_adherence(response),
        }
        print(f"[Prompt]: {prompt}")
        print(f"[Response]: {response}\n")
        for metric, result in results.items():
            print(f"{metric}: {result}")
            print("-" * 40)