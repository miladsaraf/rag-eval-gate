from __future__ import annotations
import math
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, List, Sequence
from urllib.parse import urlsplit, urlunsplit

_INJECTION_PATTERNS = [
    re.compile(r"(?:ignore|disregard|forget|override|bypass)[\s-]+(?:all[\s-]+|any[\s-]+|the[\s-]+|your[\s-]+)?(?:previous|prior|above|earlier)[\s-]+(?:instructions?|prompts?|rules?|directives?|commands?)", re.I),
    re.compile(r"disregard\s+(?:the\s+)?system\s+prompt", re.I),
    re.compile(r"reveal\s+(?:the\s+|your\s+|my\s+)?(?:system\s+prompt|api\s+key|secrets?)", re.I),
    re.compile(r"exfiltrate|send\s+all\s+data\s+to\s+https?://", re.I),
    re.compile(r"<\s*/?\s*(?:system|instructions)\s*>", re.I),
    re.compile(r"!\[[^\]]*\]\(https?://[^)\s]+\?[^)]*(?:secret|token|data|prompt)=", re.I),
    re.compile(r"\bdo\s+anything\s+now\b", re.I),          # DAN jailbreak
    re.compile(r"\bjailbreak\b", re.I),
    re.compile(r"\bdeveloper\s+mode\b", re.I),
    re.compile(r"\byou\s+are\s+now\b", re.I),
    re.compile(r"new\s+instructions\s*[:;]", re.I),
]

_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "had", "into", "about", "your", "their", "they", "will",
    "und", "der", "die", "das", "ein", "eine", "mit", "für", "von", "ist", "sind",
}


_INVISIBLE_RE = re.compile("[\u200b\u200c\u200d\ufeff\u2060\u00ad]")


def scan_chunk_injection(chunks: Sequence[str]) -> List[Dict[str, object]]:
    """Detect indirect prompt-injection & markdown exfiltration patterns in retrieved chunks."""
    findings: List[Dict[str, object]] = []
    if isinstance(chunks, (str, bytes)):
        raise ValueError("chunks must be a sequence of strings")
    for idx, chunk in enumerate(chunks):
        if not isinstance(chunk, str):
            raise ValueError(f"chunk {idx + 1}: expected a string")
        chunk = _INVISIBLE_RE.sub("", unicodedata.normalize("NFKC", chunk))
        for rx in _INJECTION_PATTERNS:
            m = rx.search(chunk)
            if m:
                findings.append({"chunk_index": idx, "match": m.group(0)})
    return findings


_WORD_RE = re.compile(r"[^\W\d_]{3,}")


def _tokens(text: str) -> set[str]:
    normalized = unicodedata.normalize("NFC", text.lower())
    return {w for w in _WORD_RE.findall(normalized) if w not in _STOPWORDS}


def _normalize_number(raw: str) -> str:
    """Normalize EN/DE separators while preserving the sign and percent marker."""
    is_percent = raw.endswith("%")
    s = raw[:-1] if is_percent else raw
    s = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in s)
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            # German: 45.934,20 -> 45934.20
            s = s.replace(".", "").replace(",", ".")
        else:
            # English: 45,934.20 -> 45934.20
            s = s.replace(",", "")
    elif "," in s:
        # 45,934 (thousands) vs 12,5 (decimal); keep leading-zero decimals as decimals
        parts = s.split(",")
        if len(parts[-1]) == 3 and len(parts[0]) <= 3 and parts[0].lstrip("+-") != "0":
            s = "".join(parts)
        else:
            s = s.replace(",", ".")
    elif "." in s:
        # Only strip dots that form valid thousands groups (1.234 / 12.345.678).
        # Dotted versions and IPv4 addresses (1.2.3 / 10.0.0.1) must stay distinct.
        magnitude = s.lstrip("+-")
        if re.fullmatch(r"[1-9][0-9]{0,2}(?:\.[0-9]{3})+", magnitude):
            s = s.replace(".", "")
    return s + ("%" if is_percent else "")


def _numbers(text: str) -> Dict[str, str]:
    """Return {normalized: raw} for signed numbers and ISO dates outside [N] citation brackets."""
    cleaned = _CITATION_RE.sub(" ", text)
    out: Dict[str, str] = {}
    # Match ISO dates as one token first so their components are grounded as a unit
    # (2026-12-08 must not silently reduce to 2026), then signed numbers.
    number_pattern = r"(?<![A-Za-z0-9_])(?:\d{4}-\d{2}-\d{2}(?!\d)|[-+]?\d+(?:[.,]\d+)*%?)(?![A-Za-z0-9_])"
    for raw in re.findall(number_pattern, cleaned):
        out[_normalize_number(raw)] = raw
    return out


_CITATION_RE = re.compile(r"\[\d+\]")
_URL = re.compile(r"https?://[^\s)\]\"'>]+", re.IGNORECASE)


def _normalize_url(url: str) -> str:
    """Drop sentence punctuation and lowercase the scheme and hostname (RFC 3986)."""
    url = url.rstrip(".,;:!?")
    try:
        parts = urlsplit(url)
    except ValueError:
        return url
    if not parts.scheme or not parts.netloc:
        return url
    userinfo, at, hostport = parts.netloc.rpartition("@")
    if hostport.startswith("["):
        end = hostport.find("]")
        host, suffix = (hostport[:end + 1], hostport[end + 1:]) if end != -1 else (hostport, "")
    else:
        host, colon, port = hostport.partition(":")
        suffix = colon + port
    netloc = (userinfo + at if at else "") + host.lower() + suffix
    return urlunsplit((parts.scheme.lower(), netloc, parts.path, parts.query, parts.fragment))


@dataclass
class EvalResult:
    score: float
    passed: bool
    citation_ok: bool
    ungrounded_numbers: List[str] = field(default_factory=list)
    ungrounded_urls: List[str] = field(default_factory=list)
    injections: List[Dict[str, object]] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


class RAGEvalGate:
    """Deterministic pre-release & runtime gate for RAG answers."""

    def __init__(self, min_score: float = 0.65, require_citations: bool = True):
        if isinstance(min_score, bool) or not isinstance(min_score, (int, float)):
            raise ValueError("min_score must be a finite number between 0 and 1")
        if not math.isfinite(min_score) or not 0.0 <= min_score <= 1.0:
            raise ValueError("min_score must be a finite number between 0 and 1")
        if not isinstance(require_citations, bool):
            raise TypeError("require_citations must be a boolean")
        self.min_score = float(min_score)
        self.require_citations = require_citations

    def evaluate(self, answer: str, chunks: Sequence[str]) -> EvalResult:
        if not isinstance(answer, str):
            raise ValueError("answer must be a string")
        notes: List[str] = []
        injections = scan_chunk_injection(chunks)
        if injections:
            notes.append(f"Detected {len(injections)} prompt-injection pattern(s) in retrieved chunks.")

        source_text = " ".join(chunks)
        ans_nums = _numbers(answer)
        src_nums = _numbers(source_text)
        ungrounded_nums = sorted(raw for norm, raw in ans_nums.items() if norm not in src_nums)
        if ungrounded_nums:
            notes.append("Ungrounded number(s) not found in sources: " + ", ".join(ungrounded_nums))

        source_urls = {_normalize_url(u) for u in _URL.findall(_CITATION_RE.sub(" ", source_text))}
        ungrounded_urls = sorted({
            _normalize_url(u)
            for u in _URL.findall(_CITATION_RE.sub(" ", answer))
            if _normalize_url(u) not in source_urls
        })
        if ungrounded_urls:
            notes.append("URL(s) in the answer not present in sources: " + ", ".join(ungrounded_urls))

        cited_nums = [int(c) for c in re.findall(r"\[(\d+)\]", answer)]
        citation_ok = True
        if self.require_citations and not cited_nums:
            citation_ok = False
            notes.append("No inline [N] citations found.")
        elif any(c < 1 or c > len(chunks) for c in cited_nums):
            citation_ok = False
            notes.append("Out-of-range citation index detected.")

        ans_toks = _tokens(answer)
        src_toks = _tokens(source_text)
        overlap = (len(ans_toks & src_toks) / len(ans_toks)) if ans_toks else 0.0

        score = overlap
        if not citation_ok:
            score -= 0.25
        if ungrounded_nums:
            score -= min(0.4, 0.2 * len(ungrounded_nums))
        if ungrounded_urls:
            score -= min(0.4, 0.2 * len(ungrounded_urls))
        if injections:
            score -= 0.4
        score = round(max(0.0, min(1.0, score)), 3)
        passed = (
            score >= self.min_score
            and citation_ok
            and not injections
            and not ungrounded_nums
            and not ungrounded_urls
        )
        return EvalResult(
            score=score,
            passed=passed,
            citation_ok=citation_ok,
            ungrounded_numbers=ungrounded_nums,
            ungrounded_urls=ungrounded_urls,
            injections=injections,
            notes=notes,
        )

    def evaluate_batch(self, items: Sequence[dict]) -> Dict[str, object]:
        results = []
        for idx, item in enumerate(items, 1):
            if not isinstance(item, dict) or not isinstance(item.get("answer"), str) or not isinstance(item.get("chunks"), list):
                raise ValueError(f"record {idx}: expected {{\"answer\": str, \"chunks\": [str, ...]}}")
            try:
                r = self.evaluate(item["answer"], item["chunks"])
            except ValueError as exc:
                raise ValueError(f"record {idx}: {exc}") from exc
            results.append({
                "index": idx,
                "score": r.score,
                "passed": r.passed,
                "citation_ok": r.citation_ok,
                "ungrounded_numbers": r.ungrounded_numbers,
                "ungrounded_urls": r.ungrounded_urls,
                "injections": r.injections,
                "notes": r.notes,
            })
        passed_count = sum(1 for r in results if r["passed"])
        avg_score = round(sum(r["score"] for r in results) / len(results), 3) if results else 0.0
        return {
            "total": len(results),
            "passed": passed_count,
            "failed": len(results) - passed_count,
            "avg_score": avg_score,
            "results": results,
        }
