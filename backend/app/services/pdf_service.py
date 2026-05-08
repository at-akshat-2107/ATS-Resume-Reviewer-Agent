import io
from pathlib import Path
from typing import Optional

import pdfplumber
import fitz  # PyMuPDF

from app.utils.logger import get_logger
from app.utils.text_cleaner import clean_text

logger = get_logger(__name__)


def extract_text_pdfplumber(file_path: str) -> str:
    """Primary extraction using pdfplumber (better for structured PDFs)."""
    text_parts = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
    except Exception as e:
        logger.warning(f"pdfplumber extraction failed: {e}")
        return ""
    return "\n".join(text_parts)


def extract_text_pymupdf(file_path: str) -> str:
    """Fallback extraction using PyMuPDF (better for complex layouts)."""
    text_parts = []
    try:
        doc = fitz.open(file_path)
        for page in doc:
            text_parts.append(page.get_text("text"))
        doc.close()
    except Exception as e:
        logger.warning(f"PyMuPDF extraction failed: {e}")
        return ""
    return "\n".join(text_parts)


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from PDF using pdfplumber first, fallback to PyMuPDF.
    Returns cleaned text.
    """
    logger.info(f"Extracting text from: {file_path}")

    text = extract_text_pdfplumber(file_path)

    # Fallback if pdfplumber returns very little text
    if len(text.strip()) < 100:
        logger.info("Falling back to PyMuPDF extraction")
        text = extract_text_pymupdf(file_path)

    cleaned = clean_text(text)
    logger.info(f"Extracted {len(cleaned)} characters from PDF")
    return cleaned


def extract_text_from_bytes(content: bytes, filename: str = "resume.pdf") -> str:
    """Extract text directly from file bytes (for in-memory uploads)."""
    tmp_path = Path("/tmp") / filename
    try:
        tmp_path.write_bytes(content)
        return extract_text_from_pdf(str(tmp_path))
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def validate_pdf(file_path: str) -> bool:
    """Check if file is a valid PDF."""
    try:
        with open(file_path, "rb") as f:
            header = f.read(5)
        return header == b"%PDF-"
    except Exception:
        return False


def get_page_count(file_path: str) -> int:
    """Return number of pages in PDF."""
    try:
        doc = fitz.open(file_path)
        count = doc.page_count
        doc.close()
        return count
    except Exception:
        return 0
