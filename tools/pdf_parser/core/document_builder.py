from core.layout_analyzer import LayoutAnalyzer
from core.text_cleaner import TextCleaner
from config import DEBUG, DEBUG_PAGES


class DocumentBuilder:

    def __init__(self, pdf_path):
        self.layout = LayoutAnalyzer(pdf_path)
        self.cleaner = TextCleaner()

    def build_document(self):

        document = []

        total_pages = len(self.layout.doc)

        if DEBUG:
            total_pages = min(total_pages, DEBUG_PAGES)


        for page_number in range(total_pages):

            print(f"Processing Page {page_number + 1}/{total_pages}")

            blocks = self.layout.get_ordered_blocks(page_number)

            page_lines = []

            for block in blocks:

                cleaned = self.cleaner.clean(block["text"])

                if cleaned:
                    page_lines.append(cleaned)

            page_text = "\n".join(page_lines)

            document.append(page_text)

        return "\n\n".join(document)