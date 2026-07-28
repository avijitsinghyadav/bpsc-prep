from config import PDF_FILE, DOCUMENT_FILE
from core.document_builder import DocumentBuilder
from utils.file_utils import save_text

def main():
    print("🚀 Starting PDF Processing...")

    builder = DocumentBuilder(PDF_FILE)

    document = builder.build_document()

   # save_text("output/document.txt", document)
    save_text(DOCUMENT_FILE, document)

    print("✅ Document created successfully.")
    print("📄 Saved to: output/document.txt")


if __name__ == "__main__":
    main()