<p align="center"><img src="https://raw.githubusercontent.com/miladsaraf/rag-eval-gate/main/assets/banner.jpg" alt="rag-eval-gate by Datanito — deterministic RAG grounding &amp; injection gate" width="100%"></p>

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

<p align="center"><b>A CI gate for RAG answers. Fails the build when an answer cites sources that do not exist, states numbers the sources never contained, or when a retrieved chunk tries to give the model orders. For EU, US, and global enterprise AI deployments.</b></p>

## Why

The most common RAG failures are easy to describe and tedious to catch by hand: an invented number, a `[3]` citation when only two chunks were retrieved, or a poisoned document saying "ignore previous instructions". `rag-eval-gate` runs deterministic checks in milliseconds, with no LLM-as-judge and no API cost, and exits non-zero in CI when the score drops below your threshold. Indirect prompt injection through retrieved content is a known risk class in LLM deployments, including in joint ANSSI and BSI guidance on zero-trust design for LLM-based systems (2025).

<p align="center"><img src="https://raw.githubusercontent.com/miladsaraf/rag-eval-gate/main/docs/rag-eval-gate.gif" alt="Terminal demo with real output" width="760"></p>

## Checks

| Check | Catches | Notes |
| :-- | :-- | :-- |
| Numeric grounding (EN and DE) | Prices, thresholds, percentages that appear in no chunk | Treats `45.934,20` and `45,934.20` as the same value; signs and `%` must match |
| URL grounding | Links without an exact normalized match in a chunk (`ungrounded_urls`) | Fails the gate and lowers the score; substring lookalikes do not count |
| Citation integrity | Missing `[N]`, or `[N]` outside `1..len(chunks)` | Disable the requirement with `--no-citations` |
| Injection scan | Instruction-override phrases and exfiltration links in chunks | Pattern-based, see limits |
| Score and report | Per-case score, batch pass/fail, HTML and JSON output | `--min-score`, `--html-out`, `--json` |

## Install

```bash
pip install rag-grounding-gate
```

> **Note:** The PyPI package name is `rag-grounding-gate` (not `rag-eval-gate`). The Python import name remains `rag_eval_gate` and the CLI command is `rag-eval-gate`.

## Quickstart

```python
from rag_eval_gate import RAGEvalGate

gate = RAGEvalGate(min_score=0.60, require_citations=True)
chunks = ["The uncompressed dataset export is 45,934.20 MB."]

assert gate.evaluate("The dataset export is 45,934.20 MB [1].", chunks).passed
bad = gate.evaluate("The dataset export is 75,000 MB [1].", chunks)
print(bad.passed, bad.ungrounded_numbers)   # False ['75,000']
```

## CLI and CI

```bash
rag-eval-gate demo eval_dataset.jsonl        # write a sample dataset (answer + chunks per line)
rag-eval-gate check eval_dataset.jsonl --min-score 0.6 --html-out report.html --json
rag-eval-gate check eval_dataset.jsonl --no-citations   # citations optional, [N] range still checked
echo $?                                      # 1 when any case fails, 2 on invalid input
```

GitHub Actions step:

```yaml
- run: pip install rag-grounding-gate
- run: rag-eval-gate check tests/rag_eval.jsonl --min-score 0.6
```

## Limits

- Grounding is **lexical**: it checks that numbers and terms appear in the chunks. It does not understand meaning, so a paraphrase that changes the sense can pass, and a correct answer worded very differently can score low.
- Numeric matching is strict by design; unit conversions (`1.5k` vs `1500`) are not inferred. Empty datasets are rejected rather than reported as successful.
- `min_score` accepts only finite values from `0.0` through `1.0`. A passing score confirms these deterministic checks, not factual or semantic correctness.
- The injection scan is a **regex list**. It will catch common phrasing and miss novel or obfuscated attacks. Treat it as a tripwire in CI, not as a defence.
- It evaluates what you give it. It does not retrieve, rank, or judge answer quality beyond these checks.

## Part of Datanito

<p align="center"><img src="https://raw.githubusercontent.com/miladsaraf/rag-eval-gate/main/assets/flow.svg" alt="Datanito AI Guardrails" width="100%"></p>

| Layer | Repository | What it does |
| :-- | :-- | :-- |
| 1 · Privacy | [`llm-pii-shield`](https://github.com/miladsaraf/llm-pii-shield) | Redacts PII and API keys before text leaves your server |
| 2 · Grounding | [`rag-eval-gate`](https://github.com/miladsaraf/rag-eval-gate) | Checks RAG answers for citations, numbers and injected instructions |
| 3 · Oversight | [`agent-approval`](https://github.com/miladsaraf/agent-approval) | Human sign-off for agent tool calls, with a tamper-evident log |
| Companion | [`pqc-cbom-scan`](https://github.com/miladsaraf/pqc-cbom-scan) | Finds quantum-vulnerable cryptography, exports a CBOM |
| Companion | [`llm-edge-runtime`](https://github.com/miladsaraf/llm-edge-runtime) | Private local AI workstation — memory, vision, web search, and sandboxed agent tools |
| Preview | [`Datanito-OSS-1-1.5B`](https://huggingface.co/datanito/Datanito-OSS-1-1.5B) | Data pipeline for the planned Datanito-OSS-1-1.5B model |

## License

MIT. Copyright (c) 2026 [Milad Saraf](https://miladsaraf.com), [Datanito](https://datanito.com). See [LICENSE](https://github.com/miladsaraf/rag-eval-gate/blob/main/LICENSE).
Questions and security reports: info@miladsaraf.com (see [SECURITY.md](https://github.com/miladsaraf/rag-eval-gate/blob/main/SECURITY.md)).
