"""
Profile Image Scanner
=====================
Uses PyMuPDF to scan the first page of a PDF for embedded images.

ATS rule: Profile photos should NOT be included in resumes because:
  - Most ATS software cannot parse image pixels
  - Photos introduce bias risks and are legally discouraged in many regions
  - Images inflate file size without adding parseable data

Returns True  → image(s) detected on page 1 (likely a profile photo)
Returns False → no images detected (ATS-safe)

Detection heuristics:
  1. Extract all embedded images from PDF page 1 via PyMuPDF
  2. Filter out tiny decorative assets (width < 80px OR height < 80px)
  3. If ≥1 substantial image remains → flag as profile photo present
  4. Also checks raw bytes if a bytes object is passed instead of a path
"""

import io
from pathlib import Path
from typing import Optional, Union

try:
    import fitz  # PyMuPDF
    _FITZ_AVAILABLE = True
except ImportError:
    _FITZ_AVAILABLE = False

# Minimum pixel dimensions to count as a "substantial" image
# (rules out tiny icons, bullets, horizontal rules embedded as images)
_MIN_IMAGE_DIM = 80   # px — both width AND height must exceed this


def scan_for_profile_image(source: Union[str, bytes, None]) -> Optional[bool]:
    """
    Scan the first page of a PDF for embedded profile-sized images.

    Args:
        source: file path (str/Path), raw bytes of a PDF, or None.

    Returns:
        True  — at least one substantial image found on page 1
        False — no substantial images found
        None  — scan could not be performed (fitz unavailable / not a PDF)
    """
    if source is None:
        return None

    if not _FITZ_AVAILABLE:
        return None

    try:
        if isinstance(source, (str, Path)):
            doc = fitz.open(str(source))
        elif isinstance(source, bytes):
            doc = fitz.open(stream=source, filetype="pdf")
        else:
            return None

        if doc.page_count == 0:
            doc.close()
            return False

        page   = doc[0]
        images = page.get_images(full=True)
        doc.close()

        for img in images:
            # img tuple: (xref, smask, width, height, bpc, colorspace, ...)
            width  = img[2]
            height = img[3]
            if width >= _MIN_IMAGE_DIM and height >= _MIN_IMAGE_DIM:
                return True  # substantial image found

        return False

    except Exception:
        return None


def scan_for_profile_image_from_parsed(parsed: dict) -> Optional[bool]:
    """
    Convenience wrapper: reads source from the parsed resume dict.

    Checks (in order):
      1. parsed['has_profile_image']  — pre-computed flag (fastest)
      2. parsed['file_bytes']         — raw PDF bytes
      3. parsed['file_path']          — path to original PDF
    """
    # Already computed by the pipeline
    if 'has_profile_image' in parsed and parsed['has_profile_image'] is not None:
        return bool(parsed['has_profile_image'])

    # Scan from bytes
    if parsed.get('file_bytes'):
        return scan_for_profile_image(parsed['file_bytes'])

    # Scan from path
    if parsed.get('file_path'):
        path = Path(parsed['file_path'])
        if path.exists() and path.suffix.lower() == '.pdf':
            return scan_for_profile_image(str(path))

    return None  # source not available — skip check
