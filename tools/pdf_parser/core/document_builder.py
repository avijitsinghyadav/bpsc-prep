from core.layout_analyzer import LayoutAnalyzer
from core.text_cleaner import TextCleaner
from config import DEBUG, DEBUG_PAGES, START_PAGE


class DocumentBuilder:

    def __init__(self, pdf_path):
        self.layout = LayoutAnalyzer(pdf_path)
        self.cleaner = TextCleaner()

    def build_document(self):

        document = []

        total_pages = len(self.layout.doc)

        # Determine page range
        if DEBUG:
            start_page = START_PAGE
            end_page = min(start_page + DEBUG_PAGES, total_pages)
        else:
            start_page = 0
            end_page = total_pages

        # Debug prints
        print(f"Total PDF Pages : {total_pages}")
        print(f"DEBUG           : {DEBUG}")
        print(f"Processing      : {start_page + 1} -> {end_page}")

        for page_number in range(start_page, end_page):

            if (
                page_number == start_page
                or (page_number + 1) % 25 == 0
                or page_number == end_page - 1
            ):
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