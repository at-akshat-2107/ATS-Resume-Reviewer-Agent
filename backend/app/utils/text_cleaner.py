import re
import unicodedata
from typing import List


def clean_text(text: str) -> str:
    """Normalize unicode, remove control characters, collapse whitespace."""
    text = unicodedata.normalize("NFKD", text)
    # Remove non-printable / control chars except newline and tab
    text = re.sub(r"[^\x09\x0A\x20-\x7E\u00A0-\uFFFF]", " ", text)
    # Collapse multiple spaces / tabs into one space
    text = re.sub(r"[ \t]+", " ", text)
    # Collapse more than 2 consecutive newlines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_whitespace(text: str) -> str:
    """Collapse all whitespace to single spaces."""
    return re.sub(r"\s+", " ", text).strip()


def extract_emails(text: str) -> List[str]:
    pattern = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    return re.findall(pattern, text)


def extract_phones(text: str) -> List[str]:
    pattern = r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3}\)?[\s\-]?)?\d{3}[\s\-]?\d{4}"
    return re.findall(pattern, text)


def extract_urls(text: str) -> List[str]:
    pattern = r"https?://[^\s]+"
    return re.findall(pattern, text)


def extract_linkedin(text: str) -> str | None:
    urls = extract_urls(text)
    for url in urls:
        if "linkedin.com" in url.lower():
            return url
    # Also match plain text patterns like linkedin.com/in/...
    match = re.search(r"linkedin\.com/in/[^\s,]+", text, re.IGNORECASE)
    return match.group(0) if match else None


def extract_github(text: str) -> str | None:
    urls = extract_urls(text)
    for url in urls:
        if "github.com" in url.lower():
            return url
    match = re.search(r"github\.com/[^\s,]+", text, re.IGNORECASE)
    return match.group(0) if match else None


def remove_special_chars(text: str, keep: str = "") -> str:
    """Remove special characters, optionally keeping specific ones."""
    pattern = rf"[^a-zA-Z0-9\s{re.escape(keep)}]"
    return re.sub(pattern, " ", text)


def tokenize(text: str) -> List[str]:
    """Simple word tokenizer."""
    return [w.lower() for w in re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.\-]{1,}\b", text)]
