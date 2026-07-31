import re

# ---------- CLEANING RULES ----------

HEADER_PATTERNS = [
    re.compile(r"CLICK HERE.*"),
    re.compile(r"Join @Apnapdfs"),
    re.compile(r"B\.P\.S\.C\. Preview"),
    re.compile(r"General Studies"),
    re.compile(r"^\(\d+\)$"),      # (5)
    re.compile(r"^\d+$"),          # page numbers

    # ---------- WRAPPED HEADER/FOOTER LEAKAGE ----------
    # The two patterns above assume the fixed header/footer text always
    # survives intact and always starts at the beginning of the line (since
    # TextCleaner uses `pattern.match()`, which anchors at position 0).
    # Stage-1 column extraction sometimes splits the fixed header/footer
    # text right at the column boundary, so only a WRAPPED TAIL of it
    # survives as its own line -- which the two patterns above miss because
    # that tail doesn't start with "Join"/"General Studies" itself.
    # Verified directly against the real PDF (`input/BPSC_PYQ_2026.pdf`):
    #
    # - The fixed header "CLICK HERE - JOIN @APNAPDFS" is confirmed to
    #   always split at the same point, leaving a line like
    #   "OIN @APNAPDFS" (680 occurrences found in a full-corpus run --
    #   essentially once per page). "@APNAPDFS" is the watermark's handle
    #   and cannot appear in legitimate question/answer/explanation content,
    #   so matching it anywhere in the line is safe.
    re.compile(r".*@\s*APNAPDFS", re.IGNORECASE),

    # - The fixed footer "B.P.S.C. Preview  (<page>)  General Studies"
    #   sometimes leaves only the page-number-plus-label tail, e.g.
    #   "47) General Studies" or "(47) General Studies" (confirmed for
    #   dozens of distinct page numbers in a full-corpus run). This is the
    #   same static "General Studies" footer label the pattern above already
    #   targets -- it is never a real subject/topic name (see
    #   Extraction_Pipeline_Architecture.md, Document-Level Findings) -- so
    #   removing this wrapped variant does not remove anything legitimate,
    #   it closes a gap in removing something already known to be noise.
    re.compile(r"^\(?\d+\)\s*General\s+Studies\s*$", re.IGNORECASE),
]

# ---------- SUBJECTS ----------

SUBJECTS = {
    "INDIAN HISTORY",
    "INDIAN POLITY AND GOVERNANCE",
    "GENERAL GEOGRAPHY",
    "ENVIRONMENT & ECOLOGY",
    "ECONOMIC AND SOCIAL DEVELOPMENT",
    "GENERAL SCIENCE",
    "GENERAL MENTAL ABILITY",
    "CURRENT EVENTS",
    "BIHAR : STATE BASED QUESTIONS",
}

# ---------- HISTORY CHAPTERS ----------

HISTORY_CHAPTERS = {
    "ANCIENT HISTORY OF INDIA",
    "MEDIEVAL HISTORY OF INDIA",
    "MODERN HISTORY OF INDIA",
}

# ---------- QUESTION ----------

QUESTION_PATTERN = re.compile(r"^\d+\.")

# ---------- ANSWER ----------

ANSWER_PATTERN = re.compile(r"^Ans\.?", re.IGNORECASE)

# ---------- EXAM ----------

EXAM_PATTERN = re.compile(
    r"\d+(st|nd|rd|th)\s+B\.?P\.?S\.?C",
    re.IGNORECASE,
)

OPTION_PATTERN = re.compile(r"^\([a-eA-E]\)")
OPTION_SPLIT_PATTERN = re.compile(r"(?=\([a-eA-E]\))")

QUESTION_NUMBER_PATTERN = re.compile(r"^(\d+)\.")

# ---------- OPTION ----------

OPTION_PREFIX_PATTERN = re.compile(r"^\([a-eA-E]\)\s*")

# ---------- ANSWER ----------

ANSWER_OPTION_PATTERN = re.compile(r"\(([a-eA-E])\)")

# ---------- SPLIT-LINE ANSWER (Failure Mode F5) ----------
# Covers the case where the "Ans." / "Ans.-" marker is on its own physical
# line and the option letter (or the disputed "*" marker) is printed on the
# line immediately following it, e.g.:
#     Ans.-
#     (a)
# or
#     Ans.
#     (a)
# These patterns are intentionally strict (they must match the WHOLE line,
# not just a substring) so that a real explanation line that merely mentions
# "(a)" somewhere in its prose is never mistaken for the split-off answer
# line.

# Matches a line containing ONLY an option letter, e.g. "(a)", "a)", "(a)."
SPLIT_ANSWER_OPTION_PATTERN = re.compile(r"^\(?([a-eA-E])\)?\.?$", re.IGNORECASE)

# Matches a line containing ONLY the disputed/unresolved answer marker.
SPLIT_ANSWER_DISPUTED_PATTERN = re.compile(r"^\(?\*\)?\.?$")

# ---------- EXPLANATION BACK-REFERENCE (Failure Mode F8) ----------
# The explanation field sometimes contains a short back-reference sentence
# instead of real prose, e.g. "See the explanation of the above question."
# Verified directly against the real source PDF (`input/BPSC_PYQ_2026.pdf`,
# via `pdftotext -layout`): at least 16 distinct real wordings were found,
# including reordered ones like "See the above question's explanation." and
# ones using "previous" instead of "above". Rather than hardcoding every
# literal wording (fragile against one this pipeline hasn't seen yet), the
# three patterns below detect the shared shape instead of one fixed
# sentence: the line starts with "See" and mentions both "explanation" and
# "above"/"previous" somewhere in it, in either order.

# The line must start with "See" (word boundary, case-insensitive).
BACK_REFERENCE_START_PATTERN = re.compile(r"^see\b", re.IGNORECASE)

# The line must mention "explanation" somewhere.
BACK_REFERENCE_EXPLANATION_WORD_PATTERN = re.compile(r"\bexplanation\b", re.IGNORECASE)

# The line must point backward via "above" or "previous" somewhere.
BACK_REFERENCE_POINTER_WORD_PATTERN = re.compile(r"\b(above|previous)\b", re.IGNORECASE)