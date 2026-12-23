"""CLI for rag-eval-gate (CI/CD, JSON summary & HTML report generator)."""
from __future__ import annotations

import argparse
import html
import json
import sys

from . import __version__
from .evaluator import RAGEvalGate


def _render_html(summary: dict) -> str:
    trs = []
    for r in summary["results"]:
        status = "<span class='ok'>PASS</span>" if r["passed"] else "<span class='fail'>FAIL</span>"
        notes = html.escape("; ".join(r["notes"]) or "Grounded")
        trs.append(f"<tr><td>{r['index']}</td><td>{status}</td><td>{r['score']:.2f}</td><td>{notes}</td></tr>")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>rag-eval-gate Report</title>
<style>body{{margin:0;background:#0c0f14;color:#eef2f7;font:14px/1.5 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif}}.w{{max-width:860px;margin:32px auto;padding:0 20px}}
.meta{{color:#94a3b8;margin-bottom:16px}}table{{width:100%;border-collapse:collapse;background:#141922;border:1px solid #232a36;border-radius:8px;overflow:hidden}}
th,td{{padding:10px 12px;border-bottom:1px solid #232a36;text-align:left}}.ok{{color:#86efac;font-weight:700}}.fail{{color:#fca5a5;font-weight:700}}</style>
</head><body><div class="w"><h1>rag-eval-gate Evaluation Report</h1>
<p class="meta">Total: {summary['total']} · Passed: {summary['passed']} · Failed: {summary['failed']} · Avg Score: {summary['avg_score']:.2f} · Built by Milad Saraf (Datanito)</p>
<table><thead><tr><th>#</th><th>Status</th><th>Score</th><th>Findings</th></tr></thead><tbody>{''.join(trs)}</tbody></table></div></body></html>"""


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="rag-eval-gate", description="CI/CD grounding & injection gate for RAG.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="cmd")

    p_chk = sub.add_parser("check", help="Evaluate JSONL dataset of {answer, chunks} records")
    p_chk.add_argument("dataset")
    p_chk.add_argument("--min-score", type=float, default=0.6)
    p_chk.add_argument("--no-citations", action="store_true", help="Do not require inline [N] citations (range is still checked)")
    p_chk.add_argument("--json", action="store_true", help="Print JSON summary")
    p_chk.add_argument("--html-out", default=None, help="Optional HTML report path")

    p_demo = sub.add_parser("demo", help="Write a sample eval_dataset.jsonl")
    p_demo.add_argument("out_jsonl")

    args = parser.parse_args(argv)
    if args.cmd == "demo":
        sample = [
            {"answer": "Blue Card IT threshold is EUR 45,934.20 [1].", "chunks": ["In 2026, the EU Blue Card IT specialist salary threshold is EUR 45,934.20."]},
            {"answer": "Refund limit is EUR 999 [1].", "chunks": ["Refunds above EUR 50 require manager approval."]},
        ]
        try:
            with open(args.out_jsonl, "w", encoding="utf-8") as f:
                for row in sample:
                    f.write(json.dumps(row) + "\n")
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"Wrote sample dataset -> {args.out_jsonl}")
        return 0
    if args.cmd == "check":
        items = []
        try:
            with open(args.dataset, "r", encoding="utf-8") as f:
                for n, line in enumerate(f, 1):
                    if line.strip():
                        try:
                            items.append(json.loads(line))
                        except json.JSONDecodeError as exc:
                            print(f"error: {args.dataset}:{n}: invalid JSON ({exc.msg})", file=sys.stderr)
                            return 2
            if not items:
                raise ValueError("dataset contains no records")
            summary = RAGEvalGate(min_score=args.min_score, require_citations=not args.no_citations).evaluate_batch(items)
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if args.html_out:
            try:
                with open(args.html_out, "w", encoding="utf-8") as f:
                    f.write(_render_html(summary))
            except OSError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 2
        if args.json:
            print(json.dumps(summary, indent=2, ensure_ascii=False))
        else:
            print(f"Evaluated {summary['total']} case(s): {summary['passed']} passed, {summary['failed']} failed (avg={summary['avg_score']:.2f})")
        return 1 if summary["failed"] else 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
