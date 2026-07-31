import fitz
import pytest

from ai_interview_platform.infrastructure.parsers.resume_parser import (
    PyMuPDFResumeParser,
)


def test_pymupdf_resume_parser_extracts_text() -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (50, 50),
        "John Doe\nExperienced Python and FastAPI Developer with PostgreSQL background.",
    )
    pdf_bytes = doc.tobytes()
    doc.close()

    parser = PyMuPDFResumeParser()
    extracted_text = parser.parse_pdf(pdf_bytes)

    assert "John Doe" in extracted_text
    assert "FastAPI Developer" in extracted_text


def test_pymupdf_resume_parser_handles_empty_or_corrupt_bytes() -> None:
    parser = PyMuPDFResumeParser()

    with pytest.raises(ValueError, match="Empty PDF file provided"):
        parser.parse_pdf(b"")

    with pytest.raises(ValueError, match="Failed to parse PDF document"):
        parser.parse_pdf(b"corrupt-data-not-a-pdf")
