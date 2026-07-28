import fitz
from rich.console import Console

console = Console()

class PDFReader:

    def __init__(self, pdf_path):
        self.pdf_path = pdf_path

    def inspect(self):
        doc = fitz.open(self.pdf_path)

        console.print(f"[green]Pages : {len(doc)}")

        # Check a few representative pages
        sample_pages = [0, 1, 2, 5, 10, 20, 50, 100]

        for page_no in sample_pages:

            if page_no >= len(doc):
                continue

            page = doc.load_page(page_no)

            console.rule(f"PAGE {page_no + 1}")

            text = page.get_text()

            print(text[:2000])

        doc.close()