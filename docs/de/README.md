# rag-eval-gate — Deutsche Kurzbeschreibung

**Ein deterministisches CI-Gate für RAG-Antworten.** Der Build schlägt fehl, wenn eine Antwort Quellen zitiert, die es nicht gibt, Zahlen nennt, die in keinem Chunk vorkommen, URLs erfindet oder ein abgerufener Chunk versucht, dem Modell Anweisungen zu geben (Prompt-Injection).

## Prüfungen

| Prüfung | Erkennt |
| :--- | :--- |
| Numerische Erdung (EN/DE) | Preise, Schwellen und Prozentwerte ohne Quellbeleg (`45.934,20` = `45,934.20`) |
| URL-Erdung | Links in der Antwort, die in keinem Chunk vorkommen |
| Zitierintegrität | Fehlende `[N]`-Zitate oder `[N]` außerhalb von `1..len(chunks)` |
| Injektionsscan | Instruktions-Override-Phrasen und Exfiltrationslinks in Chunks |

Keine LLM-as-judge-Abhängigkeit, keine API-Kosten — Läufe im Millisekundenbereich.

```python
from rag_eval_gate import RAGEvalGate

gate = RAGEvalGate(min_score=0.60)
bad = gate.evaluate("Das Mindestgehalt beträgt 75.000 EUR [1].", ["Mindestgehalt: 45.934,20 EUR."])
print(bad.passed, bad.ungrounded_numbers)  # False ['75.000']
```

CLI: `rag-eval-gate check eval_dataset.jsonl --min-score 0.6 --html-out report.html`

Die vollständige Dokumentation (Englisch) finden Sie im [Haupt-README](../README.md).
