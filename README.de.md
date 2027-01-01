<p align="center"><img src="https://raw.githubusercontent.com/miladsaraf/rag-eval-gate/main/assets/banner.jpg" alt="rag-eval-gate von Datanito — deterministisches RAG-Grounding- und Injektions-Gate" width="100%"></p>

<p align="center">
  <a href="https://pypi.org/project/rag-grounding-gate/"><img src="https://img.shields.io/pypi/v/rag-grounding-gate?color=3776ab&label=pypi" alt="pypi"></a>
  <a href="https://github.com/miladsaraf/rag-eval-gate/actions/workflows/ci.yml"><img src="https://github.com/miladsaraf/rag-eval-gate/actions/workflows/ci.yml/badge.svg" alt="tests"></a>
  <a href="https://huggingface.co/spaces/datanito/rag-eval-gate-playground"><img src="https://img.shields.io/badge/playground-live-ff9d00?style=flat-square" alt="Playground"></a>
  <img src="https://img.shields.io/badge/version-0.5.0-2563eb?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="MIT">
  <img src="https://img.shields.io/badge/runtime%20dependencies-zero-brightgreen?style=flat-square" alt="Zero runtime dependencies">
  <img src="https://img.shields.io/badge/stack-Datanito%20AI%20Guardrails-111827?style=flat-square" alt="Datanito AI Guardrails">
</p>

<p align="center"><a href="https://github.com/miladsaraf/rag-eval-gate/blob/main/README.md">English</a> | <a href="https://github.com/miladsaraf/rag-eval-gate/blob/main/README.de.md">Deutsch</a></p>

<p align="center"><b>Ein CI-Gate für RAG-Antworten. Es lässt den Build fehlschlagen, wenn eine Antwort Quellen zitiert, die nicht existieren, Zahlen nennt, die in keiner Quelle enthalten waren, oder wenn ein abgerufener Chunk dem Modell Anweisungen erteilen will. Für EU-, US- und globale Enterprise-KI-Deployments.</b></p>

## Warum

Die häufigsten RAG-Fehler sind leicht zu beschreiben und mühsam von Hand zu finden: eine erfundene Zahl, ein `[3]`-Zitat, wenn nur zwei Chunks abgerufen wurden, oder ein vergiftetes Dokument mit der Aufforderung „ignore previous instructions“. `rag-eval-gate` führt deterministische Prüfungen in Millisekunden aus — ohne LLM-as-Judge und ohne API-Kosten — und beendet den CI-Lauf mit einem Fehlercode ungleich null, sobald der Score unter Ihren Schwellenwert fällt. Indirekte Prompt-Injektion über abgerufene Inhalte ist eine bekannte Risikoklasse in LLM-Deployments, unter anderem in der gemeinsamen ANSSI- und BSI-Leitlinie zum Zero-Trust-Design für LLM-basierte Systeme (2025).

<p align="center"><img src="https://raw.githubusercontent.com/miladsaraf/rag-eval-gate/main/assets/demo.svg" alt="Terminal-Demo mit echter Ausgabe" width="760"></p>

## Prüfungen

| Prüfung | Erkennt | Hinweise |
| :-- | :-- | :-- |
| Numerische Erdung (EN und DE) | Preise, Schwellenwerte und Prozentangaben, die in keinem Chunk vorkommen | Behandelt `45.934,20` und `45,934.20` als denselben Wert; Vorzeichen und `%` müssen übereinstimmen |
| URL-Erdung | Links ohne exakt normalisierte Übereinstimmung in einem Chunk (`ungrounded_urls`) | Lässt das Gate fehlschlagen und senkt den Score; Teilzeichenketten-Ähnlichkeiten zählen nicht |
| Zitierintegrität | Fehlende `[N]`-Zitate oder `[N]` außerhalb von `1..len(chunks)` | Anforderung mit `--no-citations` deaktivierbar |
| Injektionsscan | Instruktions-Override-Phrasen und Exfiltrationslinks in Chunks | Musterbasiert, siehe Einschränkungen |
| Score und Bericht | Score pro Fall, Batch-Pass/Fail, HTML- und JSON-Ausgabe | `--min-score`, `--html-out`, `--json` |

## Installation

```bash
pip install rag-grounding-gate
```

## Schnellstart

```python
from rag_eval_gate import RAGEvalGate

gate = RAGEvalGate(min_score=0.60, require_citations=True)
chunks = ["In 2026, the EU Blue Card IT specialist minimum salary is EUR 45,934.20."]

assert gate.evaluate("The minimum salary is EUR 45,934.20 [1].", chunks).passed
bad = gate.evaluate("The minimum salary is EUR 75,000 [1].", chunks)
print(bad.passed, bad.ungrounded_numbers)   # False ['75,000']
```

## CLI und CI

```bash
rag-eval-gate demo eval_dataset.jsonl        # write a sample dataset (answer + chunks per line)
rag-eval-gate check eval_dataset.jsonl --min-score 0.6 --html-out report.html --json
rag-eval-gate check eval_dataset.jsonl --no-citations   # citations optional, [N] range still checked
echo $?                                      # 1 when any case fails, 2 on invalid input
```

GitHub-Actions-Schritt:

```yaml
- run: pip install rag-grounding-gate
- run: rag-eval-gate check tests/rag_eval.jsonl --min-score 0.6
```

## Einschränkungen

- Die Erdung ist **lexikalisch**: Sie prüft, ob Zahlen und Begriffe in den Chunks vorkommen. Sie versteht keine Bedeutung — eine sinnentstellende Umschreibung kann bestehen, und eine korrekte, aber sehr anders formulierte Antwort kann niedrig punkten.
- Die numerische Übereinstimmung ist bewusst strikt; Einheitenumrechnungen (`1.5k` gegenüber `1500`) werden nicht abgeleitet. Leere Datensätze werden abgelehnt, statt als erfolgreich gemeldet zu werden.
- `min_score` akzeptiert nur endliche Werte von `0.0` bis `1.0`. Ein bestandener Score bestätigt diese deterministischen Prüfungen, nicht die faktische oder semantische Korrektheit.
- Der Injektionsscan ist eine **Regex-Liste**. Er erkennt gängige Formulierungen und übersieht neuartige oder obfuskierte Angriffe. Behandeln Sie ihn als Stolperdraht in CI, nicht als Verteidigung.
- Bewertet wird das, was Sie übergeben. RAG-Abruf, Ranking oder Bewertung der Antwortqualität darüber hinaus findet nicht statt.

## Teil von Datanito

<p align="center"><img src="https://raw.githubusercontent.com/miladsaraf/rag-eval-gate/main/assets/flow.svg" alt="Datanito AI Guardrails" width="100%"></p>

| Schicht | Repository | Was es tut |
| :-- | :-- | :-- |
| 1 · Datenschutz | [`llm-pii-shield`](https://github.com/miladsaraf/llm-pii-shield) | Schwärzt PII und API-Keys, bevor Text Ihren Server verlässt |
| 2 · Erdung | [`rag-eval-gate`](https://github.com/miladsaraf/rag-eval-gate) | Prüft RAG-Antworten auf Zitate, Zahlen und injizierte Anweisungen |
| 3 · Aufsicht | [`agent-approval`](https://github.com/miladsaraf/agent-approval) | Menschliche Freigabe für Agent-Tool-Aufrufe mit manipulationssicherem Log |
| Begleitend | [`pqc-cbom-scan`](https://github.com/miladsaraf/pqc-cbom-scan) | Findet quantenanfällige Kryptografie und exportiert eine CBOM |
| Begleitend | [`llm-edge-runtime`](https://github.com/miladsaraf/llm-edge-runtime) | Private lokale KI-Workstation — Gedächtnis, Vision, Websuche und sandboxed Agent-Tools |
| Vorschau | [`Datanito-OSS-1-1.5B`](https://huggingface.co/datanito/Datanito-OSS-1-1.5B) | Datenpipeline für das geplante Modell Datanito-OSS-1-1.5B |

## Lizenz

MIT. Copyright (c) 2026 [Milad Saraf](https://miladsaraf.com), [Datanito](https://datanito.com). Siehe [LICENSE](https://github.com/miladsaraf/rag-eval-gate/blob/main/LICENSE).
Fragen und Sicherheitsmeldungen: info@miladsaraf.com (siehe [SECURITY.md](https://github.com/miladsaraf/rag-eval-gate/blob/main/SECURITY.md)).
