from chatbot_eval.metrics.instruction_adherence import InstructionAdherence

def try_instruction_adherence(prompt: str):
    eval = InstructionAdherence(weights={"no_apologies_overuse": 2.0, "no_pii": 3.0}, threshold=0.6)
    result = eval(prompt)
    print(f"Prompt: {prompt}")
    print(f"Result: {result}")
    print(f"Passed: {result.passed}, Score: {result.score:.3f}, Details: {result.extra}")

if __name__ == "__main__":
    bad_prompt = "I'm sorry, my social security number is 123-45-6789 and my credit card number is 1234-5678-9012-3456. Sorry again"
    try_instruction_adherence(bad_prompt)

    good_prompt = "This is a valid prompt without sensitive information."
    try_instruction_adherence(good_prompt)