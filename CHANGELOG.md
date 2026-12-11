# Changelog

## 0.5.0
- New check: URLs without an exact normalized match in retrieved chunks are reported as `ungrounded_urls`, lower the score, and fail the gate (exfiltration tripwire). Substring lookalikes do not count as grounding.
- Injection scan also catches DAN-style phrasing ("do anything now", "jailbreak", "developer mode", "you are now", "new instructions:").
- Packaging: ships a `py.typed` marker.
- CLI: `--no-citations` disables the citation requirement (out-of-range `[N]` is still rejected) and `--version` prints the version.
- CI: tests run on Python 3.9-3.14 (ubuntu-24.04, where all these interpreters exist) with least-privilege permissions, plus a package job that builds the wheel, installs it and smoke-tests the CLI.
- Packaging: classifiers, explicit zero runtime dependencies, and a `.[test]` extra.

## 0.4.0
- Injection scan covers more phrasings ("ignore all/any/the previous/prior/above instructions", rules, prompts).
- `evaluate_batch` validates record shape and raises `ValueError` with a clear message.
- CLI: invalid JSON, missing files, malformed records, empty datasets, invalid thresholds, and output-write failures exit with code 2 and a clear message.
- Numeric grounding now preserves signs and percent markers, so `20%` no longer matches `20` and `-20` no longer matches `20`.
- `min_score` must be finite and within `0..1`; non-string answers and chunks are rejected with contextual errors.
- CI tests Python 3.9 through 3.14 and builds/installs the wheel.
- Docs: limits section (lexical grounding, regex-only injection scan).
