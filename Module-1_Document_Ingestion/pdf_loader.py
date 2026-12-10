"""
Module 1 : Document Ingestion
File : pdf_loader.py
Purpose : Read PDF files and extract text.
"""

from pathlib import Path
from pypdf import PdfReader


class PDFLoader:

    def __init__(self, pdf_folder):
        self.pdf_folder = Path(pdf_folder)

    def load_pdfs(self):
        documents = []

        pdf_files = list(self.pdf_folder.glob("*.pdf"))

        if not pdf_files:
            print("No PDF files found.")
            return documents

        print(f"Found {len(pdf_files)} PDF(s).\n")

        for pdf in pdf_files:
            documents.append(self.load_single_pdf(pdf))

        return documents

    def load_single_pdf(self, pdf_path):
        """Extract text from a single PDF file."""
        pdf = Path(pdf_path)
        if not pdf.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf}")

        print(f"Reading : {pdf.name}")
        reader = PdfReader(pdf)
        pages = []

        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text()
            pages.append({
                "page_number": page_number,
                "text": page_text or ""
            })

        page_texts = [page["text"] for page in pages if page["text"]]
        text = "\n".join(page_texts)
        if text:
            text += "\n"

        print(f"Finished : {pdf.name} ({len(reader.pages)} pages, {len(text)} chars)")
        print("-" * 50)

        return {
            "filename": pdf.name,
            "text": text,
            "pages": pages,
            "page_count": len(reader.pages),
            "extracted_chars": len(text)
        }


if __name__ == "__main__":

    loader = PDFLoader("data/pdfs")

    docs = loader.load_pdfs()

    print("\nSummary")
    print("=" * 40)

    for doc in docs:

        print(doc["filename"])
        print(f"Characters : {len(doc['text'])}")