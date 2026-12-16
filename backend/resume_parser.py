
"""
resume_parser.py
Stage 3: Extract raw text from a PDF resume using PyMuPDF.
"""

from pathlib import Path

import pymupdf

# Minimum number of characters required from a PDF.
MIN_TEXT_LENGTH = 100


class ResumeParseError(Exception):
    """Raised when a PDF cannot be read or does not contain usable text."""


def extract_text_from_pdf(pdf_path):
    """
    Read a PDF file and return all its text as one string.

    Raises ResumeParseError with a clear message if anything goes wrong.
    """
    path = Path(pdf_path)

    # Check 1: Does the file exist?
    if not path.exists():
        raise ResumeParseError(f"File not found: {path}")

    # Check 2: Is it a PDF?
    if path.suffix.lower() != ".pdf":
        raise ResumeParseError(f"Not a PDF file: {path.name}")

    # Check 3: Read and open the PDF safely using in-memory bytes.
    try:
        pdf_bytes = path.read_bytes()
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as error:
        raise ResumeParseError(
            f"Invalid or corrupted PDF: {error}"
        ) from error

    # Extract text from every page.
    try:
        if doc.needs_pass:
            raise ResumeParseError("PDF is password-protected.")

        if doc.page_count == 0:
            raise ResumeParseError("PDF has no pages.")

        pages_text = []

        for page in doc:
            pages_text.append(page.get_text("text", sort=True))

        text = "\n".join(pages_text).strip()

    except ResumeParseError:
        raise
    except Exception as error:
        raise ResumeParseError(
            f"Error while extracting text: {error}"
        ) from error
    finally:
        doc.close()

    # Check 4: Did we actually extract usable text?
    if len(text) == 0:
        raise ResumeParseError(
            "No text found. This may be a scanned PDF (image only) that needs OCR."
        )

    if len(text) < MIN_TEXT_LENGTH:
        raise ResumeParseError(
            f"Insufficient text extracted ({len(text)} characters)."
        )

    return text
