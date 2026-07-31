"""
Stage-0 INDEX harvesting for subject/chapter/topic detection.

Root cause this fixes (found during production dataset validation): the
printed front-matter INDEX (table of contents) lists every subject, chapter,
and topic name as short, heading-shaped lines with trailing page ranges. The
existing `StructureParser` heading detection can't tell an INDEX line apart
from a real body heading, so it was walking through the *entire INDEX* as if
it were body content -- setting `context.chapter` from the first INDEX
fragment it happened to land on (confirmed: this locked `chapter` at
"l Energy Resources" for literally the rest of the 680-page document, since
`context.chapter` is only ever reset by `is_subject()` firing again, and
`is_subject()` never matches again after the INDEX ends).

Meanwhile, real body chapter/subject dividers *do* exist further into the
document, but confirmed (directly, against the real extracted text) to
sometimes render corrupted in ways an exact-string match can't survive:
    - "MEDIEVAL HISTORY OF INDIA" / "MODERN HISTORY OF INDIA" -- extract
      cleanly, but were being swallowed into `topic` because `chapter` was
      already locked by the INDEX-walk bug above.
    - "ChemiStry" / "BioloGy" -- odd internal capitalization.
    - "PHY" -- truncated form of "Physics" (column-crop boundary artifact).
    - "POlITy ERnAnCE" -- a badly mangled form of
      "Indian Polity and Governance" (only "polity" survives intact).

This module harvests the INDEX itself (which extracts far more reliably in
bulk than any single body banner) into an ordered list of
(subject, kind, text) entries, and exposes a boundary line index so the
INDEX can be excluded from ever being treated as body content. StructureParser
uses this ordered list as a forward-looking, best-effort reference to confirm
body headings and correctly advance subject/chapter/topic even when the body
banner text itself is partially corrupted -- falling back to the pre-existing
shape-based heading detection whenever no confident match is found.
"""

from __future__ import annotations

import re

from core.rules import SUBJECTS

_DIGIT = re.compile(r"\d")
_NON_ALPHA = re.compile(r"[^a-zA-Z\s]")
_WHITESPACE = re.compile(r"\s+")

# ---------------------------------------------------------------------------
# Page markers
#
# Added to support subjects with zero TOC children (confirmed real case:
# "Environment & Ecology 282-291" -- the INDEX gives it a page range but no
# "l "/"q " bulleted breakdown, unlike all 8 other subjects). Page identity
# does not otherwise survive into the text `StructureParser` sees --
# `DocumentBuilder` joins all pages into one string with no page markers,
# and `TextCleaner` actively strips bare page-number lines as noise before
# that join even happens. `DocumentBuilder` emits one of these sentinel
# lines per page (after cleaning, so it can never collide with real content
# or be touched by HEADER_PATTERNS); `StructureParser` recognizes it to
# track which page it's currently on, purely so a subject with no
# text-matchable children can still be activated by page number alone.
# ---------------------------------------------------------------------------

_PAGE_MARKER_PATTERN = re.compile(r"^\x00PAGE:(\d+)\x00$")
_PAGE_RANGE_PATTERN = re.compile(r"(\d+)\s*-\s*(\d+)")


def format_page_marker(page_number: int) -> str:
    """The sentinel line `DocumentBuilder` emits once per page."""

    return f"\x00PAGE:{page_number}\x00"


def parse_page_marker(line: str):
    """Returns the page number if `line` is a page marker, else None."""

    match = _PAGE_MARKER_PATTERN.match(line)
    return int(match.group(1)) if match else None


def parse_page_range(raw: str):
    """Extract a (start_page, end_page) tuple from a raw INDEX line such as
    "Environment & Ecology 282-291", or None if no page range is present."""

    text = raw.replace("\x01", " ")
    match = _PAGE_RANGE_PATTERN.search(text)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def normalize_entry_text(raw: str) -> str:
    """Reduce a harvested (or candidate body-heading) string to a bare,
    lowercase, letters-only form suitable for fuzzy comparison: strip the
    INDEX's control-character bullets, cut off at the first digit (page
    numbers / page ranges never appear in real body headings), drop any
    remaining punctuation, and collapse whitespace."""

    text = raw.replace("\x01", " ")

    match = _DIGIT.search(text)
    if match:
        text = text[: match.start()]

    text = _NON_ALPHA.sub(" ", text)
    text = _WHITESPACE.sub(" ", text).strip().lower()

    return text


# Two of the nine canonical subjects were confirmed, directly against the
# real INDEX text, to never satisfy the strict `is_subject()` membership
# check even inside the INDEX itself, because the printed line has extra
# text glued onto the same physical line that an exact match can't survive:
#   "Environment & Ecology 282-291"  (trailing page range, no line break)
#   "\x01 General Science"            (leading control-character bullet)
# Both normalize (digit-cut, punctuation-stripped, lowercased) to exactly
# their canonical subject name, so a normalized-equality fallback recovers
# both without loosening `is_subject()` itself (which stays untouched and
# exact for every other call site).
_SUBJECTS_BY_NORM = {normalize_entry_text(subject): subject.title() for subject in SUBJECTS}


def normalize_display_text(raw: str) -> str:
    """Like `normalize_entry_text`, but keeps original casing/punctuation for
    use as the actual `chapter`/`topic` value shown to readers."""

    text = raw.replace("\x01", " ")

    match = _DIGIT.search(text)
    if match:
        text = text[: match.start()]

    text = _WHITESPACE.sub(" ", text).strip()
    text = text.rstrip(" -:")

    return text


def entries_match_strict(candidate_norm: str, entry_norm: str) -> bool:
    """Exact or prefix match only -- see `entries_match` for the full,
    looser check. Kept separate so callers scanning a lookahead window can
    prefer a strict match anywhere in the window over a looser word-overlap
    match earlier in the window (chapter names within the same subject
    often share generic words, e.g. "Ancient History of India" / "Medieval
    History of India" both contain "history"/"india")."""

    if not candidate_norm or not entry_norm:
        return False

    if candidate_norm == entry_norm:
        return True

    shortest, longest = sorted((candidate_norm, entry_norm), key=len)
    if len(shortest) >= 3 and longest.startswith(shortest):
        return True

    return False


def entries_match(candidate_norm: str, entry_norm: str) -> bool:
    """True if a normalized body-heading candidate confidently refers to the
    same harvested INDEX entry, tolerating the specific corruption patterns
    confirmed against the real PDF (truncation, e.g. "phy" -> "physics";
    partial word survival, e.g. "polity ernance" -> "indian polity and
    governance")."""

    if entries_match_strict(candidate_norm, entry_norm):
        return True

    candidate_words = {w for w in candidate_norm.split() if len(w) >= 5}
    entry_words = {w for w in entry_norm.split() if len(w) >= 5}
    if candidate_words & entry_words:
        return True

    return False


def harvest_index(lines, is_subject, is_question_start):
    """Parse the document's front-matter INDEX into an ordered list of
    entries and the line index at which real body content begins.

    Returns (boundary, entries), where entries is a list of dicts:
        {"subject": <canonical subject string>,
         "kind": "chapter" | "topic" | "subject",
         "norm": <normalized text for matching, "" for kind="subject">,
         "display": <clean text for context.chapter/context.topic, "" for
                     kind="subject">,
         "start_page": <int or None>,
         "end_page": <int or None>}

    Every entry gets `start_page`/`end_page` parsed directly from its own
    raw INDEX line (`parse_page_range`) whenever present -- the TOC prints
    an explicit page range for the great majority of chapter/topic lines
    (e.g. "l Economic Development 292-319"), not just for whole subjects.
    This is what lets `StructureParser` fall back to page-number activation
    for *any* entry, not only ones specially flagged -- there is no
    subject- or entry-specific logic here or in `StructureParser`; an entry
    with no parseable page range on its own line (common for some chapter-
    level dividers, e.g. "q Physics" alone) simply has `start_page=None`
    and is never page-activatable, relying on text-matching only, exactly
    as before this capability existed.

    A subject confirmed to have zero "l "/"q " bulleted children in the
    INDEX before the next subject starts (real case: "Environment & Ecology
    282-291", printed as a bare subject+page-range line with no breakdown
    underneath, unlike the other 8 subjects) gets exactly one synthetic
    entry of kind "subject" (`norm`/`display` empty, so `entries_match`/
    `entries_match_strict` -- which both require non-empty operands -- can
    never select it during text-based matching; it can only ever be
    activated by page number). Subjects with real children are completely
    unaffected by this and continue to work exactly as before.

    `is_subject`/`is_question_start` are passed in (rather than imported)
    so this module has no dependency on StructureParser and can be unit
    tested in isolation.
    """

    boundary = next(
        (i for i, line in enumerate(lines) if is_question_start(line)),
        len(lines),
    )

    entries = []
    current_subject = None
    current_subject_page_range = None
    current_subject_has_children = False
    buffer = []
    buffer_kind = None

    def flush():
        nonlocal buffer, buffer_kind, current_subject_has_children

        if buffer_kind is not None and current_subject is not None and buffer:
            raw = " ".join(buffer)
            norm = normalize_entry_text(raw)
            if len(norm) >= 3:
                page_range = parse_page_range(raw)
                entries.append(
                    {
                        "subject": current_subject,
                        "kind": buffer_kind,
                        "norm": norm,
                        "display": normalize_display_text(raw),
                        "start_page": page_range[0] if page_range else None,
                        "end_page": page_range[1] if page_range else None,
                    }
                )
                current_subject_has_children = True

        buffer = []
        buffer_kind = None

    def switch_subject(name, raw_line):
        nonlocal current_subject, current_subject_page_range
        nonlocal current_subject_has_children

        # The subject we're leaving had zero bulleted children -- its own
        # INDEX line is the only reference text available for it, so emit
        # a page-range-only entry instead of silently letting its real
        # body content inherit whatever subject came before it.
        if (
            current_subject is not None
            and not current_subject_has_children
            and current_subject_page_range is not None
        ):
            start_page, end_page = current_subject_page_range
            entries.append(
                {
                    "subject": current_subject,
                    "kind": "subject",
                    "norm": "",
                    "display": "",
                    "start_page": start_page,
                    "end_page": end_page,
                }
            )

        current_subject = name
        current_subject_page_range = parse_page_range(raw_line)
        current_subject_has_children = False

    for line in lines[:boundary]:

        if parse_page_marker(line) is not None:
            # Pure page metadata (see module docstring) -- never real INDEX
            # content, so it must not be folded into a buffer as noise.
            continue

        if is_subject(line):
            flush()
            switch_subject(line.strip().title(), line)
            continue

        normalized_line = normalize_entry_text(line)
        if normalized_line in _SUBJECTS_BY_NORM:
            flush()
            switch_subject(_SUBJECTS_BY_NORM[normalized_line], line)
            continue

        if len(line) >= 2 and line[0] in ("q", "l") and line[1] == " ":
            flush()
            buffer_kind = "chapter" if line[0] == "q" else "topic"
            buffer = [line[1:].strip()]
            continue

        if line in ("q", "l"):
            flush()
            buffer_kind = "chapter" if line == "q" else "topic"
            buffer = []
            continue

        if buffer_kind is not None:
            # Continuation of a wrapped entry, or an interleaved noise
            # fragment (e.g. watermark-splitting artifacts) -- both are
            # harmless to append here since normalization cuts the entry
            # off at its first digit and strips non-letters anyway.
            buffer.append(line)

        # else: pre-INDEX noise seen before any subject header -- skip.

    flush()

    # The very last subject in the INDEX gets the same zero-children check
    # applied at the point real body content begins (`boundary`), since
    # there's no "next subject" line to trigger it otherwise.
    if (
        current_subject is not None
        and not current_subject_has_children
        and current_subject_page_range is not None
    ):
        start_page, end_page = current_subject_page_range
        entries.append(
            {
                "subject": current_subject,
                "kind": "subject",
                "norm": "",
                "display": "",
                "start_page": start_page,
                "end_page": end_page,
            }
        )

    return boundary, entries
