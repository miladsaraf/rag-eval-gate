"""End-to-end demo combining all 3 layers of Datanito AI Guardrails:
1. llm-pii-shield (privacy redaction)
2. rag-eval-gate (grounding & injection check)
3. agent-approval (human oversight & hash-chained audit)
"""
from llm_pii_shield import Shield
from rag_eval_gate import RAGEvalGate
from agent_approval import ApprovalGate, CallbackBackend, Decision, verify_audit_log

# Layer 1: Redact PII before prompt reaches LLM
shield = Shield.for_region("DE")
raw_ticket = "Refund EUR 120 to DE89 3704 0044 0532 0130 00 for anna@firma.de"
safe_ticket, mapping = shield.redact(raw_ticket)

# Layer 2: Verify RAG answer grounding & injection safety
chunks = ["Policy: Refunds up to EUR 120 are eligible when order status is cancelled."]
rag_answer = "Order is eligible for a EUR 120 refund [1]."
eval_res = RAGEvalGate(min_score=0.45).evaluate(rag_answer, chunks)
assert eval_res.passed, eval_res.notes

# Layer 3: Gate the actual refund tool call with human approval + audit log
gate = ApprovalGate(
    CallbackBackend(lambda req: Decision(True, approver="finance-lead", comment="Verified")),
    audit_path="stack_audit.jsonl",
)

@gate.require(when=lambda amount, **_: amount > 50)
def execute_refund(iban_token: str, amount: float) -> str:
    real_iban = Shield.restore(iban_token, mapping)
    return f"Executed EUR {amount:.2f} refund to {real_iban}"

print(execute_refund("<IBAN_1>", 120.0))
print("Audit chain verified:", verify_audit_log("stack_audit.jsonl"))
