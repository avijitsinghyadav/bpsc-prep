from core.rules import HEADER_PATTERNS


class TextCleaner:

    def clean(self, text):

        cleaned = []

        for line in text.splitlines():

            line = line.strip()

            if not line:
                continue

            remove = False

            for pattern in HEADER_PATTERNS:

                if pattern.match(line):
                    remove = True
                    break

            if not remove:
                cleaned.append(line)

        return "\n".join(cleaned)