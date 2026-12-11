from rag_eval_gate import RAGEvalGate

gate = RAGEvalGate(min_score=0.5)
chunks = ["EU Blue Card IT specialist minimum gross salary is EUR 45,934.20."]
print("Good:", gate.evaluate("Minimum salary is EUR 45,934.20 [1].", chunks))
print("Hallucinated:", gate.evaluate("Minimum salary is EUR 80,000 [1].", chunks))
