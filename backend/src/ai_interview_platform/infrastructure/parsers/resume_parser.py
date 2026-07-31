import fitz  # PyMuPDF


class PyMuPDFResumeParser:
    def parse_pdf(self, pdf_bytes: bytes) -> str:
        """Extract plain text from a PDF binary stream in memory.

        Raises ValueError if the PDF is corrupt or contains no readable text.
        """
        if not pdf_bytes:
            raise ValueError("Empty PDF file provided.")

        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        except Exception as err:
            raise ValueError(f"Failed to parse PDF document: {err}") from err

        text_pages: list[str] = []
        for page in doc:
            page_text = page.get_text("text")
            if page_text and page_text.strip():
                text_pages.append(page_text.strip())

        doc.close()

        extracted_text = "\n\n".join(text_pages).strip()
        if not extracted_text:
            raise ValueError("No extractable text found in PDF document.")

        return extracted_text
