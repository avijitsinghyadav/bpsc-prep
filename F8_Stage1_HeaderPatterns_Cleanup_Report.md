# Stage-1 Extraction Cleanup — HEADER_PATTERNS Fix + Before/After Report

**Scope:** `tools/pdf_parser/core/rules.py` (`HEADER_PATTERNS` only) + one new test file. No
other file touched. The resolver (`parsers/back_reference_resolver.py`) was not modified — it was
only re-run, unchanged, against cleaner input. No new features, no F10, no architecture changes.

## 1. The fix

Added two entries to `HEADER_PATTERNS` in `core/rules.py`:

```python
# Wrapped watermark fragment: "CLICK HERE - JOIN @APNAPDFS" splits at the column
# boundary on every page, leaving "OIN @APNAPDFS" as its own line (confirmed
# 680 occurrences — once per page — in the prior verification run).
re.compile(r".*@\s*APNAPDFS", re.IGNORECASE),

# Wrapped footer fragment: "B.P.S.C. Preview (<page>) General Studies" splits the
# same way, leaving "<page>) General Studies" / "(<page>) General Studies" as its
# own line. This is the same static, non-subject "General Studies" footer label
# the existing pattern already targets — just the wrapped remainder of it.
re.compile(r"^\(?\d+\)\s*General\s+Studies\s*$", re.IGNORECASE),
```

Both are scoped as tightly as the evidence supports: the watermark pattern only matches on the
literal, unique string `@APNAPDFS` (cannot coincide with real content); the footer pattern requires
the *entire* line to be digits + `General Studies` (verified against 68 distinct page-number
variants found in the corpus, from `00)` through `68)`), so a real heading that merely starts with
a number followed by unrelated text is untouched.

## 2. Requirement 2 — legitimate heading detection was not weakened

Explicit regression tests prove this (see below), and it's also confirmed by the full-corpus
before/after run: **total parsed blocks are identical (4,941 → 4,941)** — the cleanup removed noise
lines before `StructureParser` ever saw them; it did not change how any real question or heading
gets segmented.

## 3. Regression tests added

New file `tests/test_text_cleaner.py`, 15 tests, covering: the confirmed real-world watermark
fragment (plain, case-insensitive, extra-whitespace variants), the original unwrapped watermark
pattern still working, the footer fragment across 5 different real page numbers plus a
parenthesized variant, the original bare `"General Studies"` pattern still working, and five
"must NOT be stripped" tests for real chapter/topic/question text — including a deliberately
adversarial case (`"(1857) Revolt in Bihar"`, `"47) Bihar Renaissance Movement"`) that looks
superficially similar to the new footer pattern but isn't it, to directly prove specificity.

Full suite result (`python -m unittest discover -s tests -t . -v`, run from `tools/pdf_parser`):

```
Ran 28 tests in 0.001s
OK
```

(13 pre-existing F5 tests + 5 pre-existing F8 tests + 15 new text_cleaner tests, all failures: 0.)

## 4. Full-PDF before/after run

Same method as the F8 verification report: real `StructureParser`/`QuestionParser`/
`back_reference_resolver` (all unmodified), Stage-1 extraction via `pdfplumber` (the fitz
substitute necessitated by this sandbox, documented previously — unchanged since then), run
against all 680 pages of `input/BPSC_PYQ_2026.pdf`, once with the old `HEADER_PATTERNS` and once
with the new ones.

| Metric | Before | After | Change |
|---|---|---|---|
| Questions/blocks parsed | 4,941 | 4,941 | **0** (confirms requirement 2) |
| Distinct topic values detected | 494 | 394 | −100 |
| Topic assignments contaminated by the two noise patterns | 3,133 | 0 | −3,133 |
| Back-references found | 476 | 477 | +1 (see note) |
| Back-references resolved | 356 | 460 | **+104** |
| Back-references unresolved | 120 | 17 | **−103 (85.8% reduction)** |

**Note on the +1:** `HEADER_PATTERNS` strips matching lines everywhere they appear, not just at
heading positions — the same watermark fragments were also occasionally landing mid-explanation
(confirmed directly in the earlier verification report's Jahangir/Hawkins example). Removing one
made one previously-differently-shaped explanation field match `is_back_reference()` where it
didn't before. This is an expected, positive side effect of cleaner Stage-1 text, not a resolver
change.

## 5. Honest accounting of the remaining 17 unresolved cases

I traced all 17 the same way as the original verification report, to confirm the fix didn't just
move the problem around:

- **15 of 17 (88%)** are cascades from **6 distinct root fragments**, and every single one of
  those 6 roots is the *same, already-documented, out-of-scope* Failure Mode F2 (a
  "Consider the following statements"-style question mis-split by `StructureParser`, leaving an
  orphan zero-option fragment with nothing to inherit) — e.g. index 432 (`"The rebels did not have
  a unified programme and ideology"`, 0 options), index 1479 (`"At present, António Guterres is
  the Secretary-General of the United Nations."`, 0 options), and four others of the same shape.
  This is *not* a footer/watermark issue and was correctly left untouched.

  Worth being direct about: this count went **up** slightly from the original run's 10, not down.
  That's not a regression — before the fix, several of these chains never made it far enough back
  to reach these fragments; they were stopped earlier by the (now-fixed) false topic-boundary bug.
  Removing that earlier, wrong stopping point let the resolver correctly walk further back and run
  into the *next* real problem in line, which is this separate, pre-existing, already-documented
  gap. The true size of the F2 problem was partially hidden by the footer-leakage bug before; now
  it's visible and accurately counted.

- **2 of 17 (12%)** — indices 970/971 ("Grand Old Man of India" cluster) — hit a heading boundary
  against a topic (`"Magazines, Books And Their Authors"`) that is **not** shaped like either
  pattern I was asked to fix (no `@APNAPDFS`, no `"<n>) General Studies"`). This is a different,
  separate heading-detection edge case — possibly a genuine topic change in the source, possibly a
  different heuristic misfire — outside this task's scope. It is reported here for completeness,
  not fixed.

Zero of the 17 are new failures introduced by this change; all are pre-existing, separately
documented issues that were previously partially masked by the bug this task fixed.

## 6. Files changed

- `tools/pdf_parser/core/rules.py` — two new `HEADER_PATTERNS` entries (shown above). Nothing else
  in this file changed.
- `tools/pdf_parser/tests/test_text_cleaner.py` — new file, 15 tests.
- `parsers/back_reference_resolver.py` — **not modified**, per your instruction.
- No Flutter code, no other parser modules, no package renames or file moves.

Stopping here per your instruction.
