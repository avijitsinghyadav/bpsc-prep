from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
IMAGE_DIR = OUTPUT_DIR / "images"

PDF_FILE = INPUT_DIR / "BPSC_PYQ_2026.pdf"
# Debug Settings
DEBUG = False

# Zero-based page index
# PDF page 5 = index 4
START_PAGE = 4

DEBUG_PAGES = 15