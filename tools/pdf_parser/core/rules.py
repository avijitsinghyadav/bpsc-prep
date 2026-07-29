import re

# ---------- CLEANING RULES ----------

HEADER_PATTERNS = [
    re.compile(r"CLICK HERE.*"),
    re.compile(r"Join @Apnapdfs"),
    re.compile(r"B\.P\.S\.C\. Preview"),
    re.compile(r"General Studies"),
    re.compile(r"^\(\d+\)$"),      # (5)
    re.compile(r"^\d+$"),          # page numbers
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