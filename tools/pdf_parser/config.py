from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
IMAGE_DIR = OUTPUT_DIR / "images"

PDF_FILE = INPUT_DIR / "BPSC_PYQ_2026.pdf"
DOCUMENT_FILE = OUTPUT_DIR / "document.txt"

DEBUG = True
DEBUG_PAGES = 10