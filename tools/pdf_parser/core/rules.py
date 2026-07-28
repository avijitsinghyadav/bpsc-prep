import re

HEADER_PATTERNS = [
    re.compile(r"CLICK HERE.*"),
    re.compile(r"Join @Apnapdfs"),
    re.compile(r"B\.P\.S\.C\. Preview"),
    re.compile(r"General Studies"),
    re.compile(r"^\(\d+\)$"),
    re.compile(r"^\d+$"),
]