import fitz


class LayoutAnalyzer:

    def __init__(self, pdf_path):
        self.doc = fitz.open(pdf_path)

    def get_ordered_blocks(self, page_number):

        page = self.doc.load_page(page_number)

        blocks = page.get_text("blocks")

        page_width = page.rect.width
        midpoint = page_width / 2

        left = []
        right = []

        for block in blocks:

            x0, y0, x1, y1, text = block[:5]

            if not text.strip():
                continue

            item = {
                "x": x0,
                "y": y0,
                "text": text.strip()
            }

            if x0 < midpoint:
                left.append(item)
            else:
                right.append(item)

        left.sort(key=lambda b: b["y"])
        right.sort(key=lambda b: b["y"])

        return left + right