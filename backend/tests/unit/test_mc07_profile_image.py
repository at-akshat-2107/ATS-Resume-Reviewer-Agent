"""
Unit tests for MC-07 — No Profile Image  (1 pt)
================================================
Tests cover:
  A. image_scanner utility  (scan_for_profile_image, scan_for_profile_image_from_parsed)
  B. MC-07 rule inside score_identity_contact

Run with:
    cd backend
    pytest tests/unit/test_mc07_profile_image.py -v

PDF fixtures are built in-memory using PyMuPDF so no external files are needed.
"""

import io
import struct
from pathlib import Path

import fitz          # PyMuPDF — already a project dependency
import pytest

from app.services.brd_modules.image_scanner import (
    _MIN_IMAGE_DIM,
    scan_for_profile_image,
    scan_for_profile_image_from_parsed,
)
from app.services.brd_modules.mc_module import score_identity_contact


# ── PDF fixture helpers ───────────────────────────────────────────────────────

def _blank_pdf_bytes() -> bytes:
    """A valid single-page PDF with no embedded images."""
    doc  = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 50), "John Doe  |  john@example.com  |  +91 9876543210")
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


def _make_png(width: int, height: int) -> bytes:
    """Generate a valid PNG of the given pixel size using Pillow."""
    from PIL import Image as PILImage
    img = PILImage.new("RGB", (width, height), color=(200, 100, 80))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _pdf_with_large_image_bytes(width=200, height=200) -> bytes:
    """A single-page PDF with one embedded PNG image of given pixel dimensions."""
    png_bytes = _make_png(width, height)
    doc  = fitz.open()
    page = doc.new_page(width=595, height=842)
    rect = fitz.Rect(50, 50, 50 + width, 50 + height)
    page.insert_image(rect, stream=png_bytes)
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


def _pdf_with_tiny_image_bytes(width=30, height=30) -> bytes:
    """PDF with a small decorative image (below MIN_IMAGE_DIM threshold)."""
    return _pdf_with_large_image_bytes(width=width, height=height)


def _pdf_path(tmp_path: Path, content: bytes, name="resume.pdf") -> str:
    p = tmp_path / name
    p.write_bytes(content)
    return str(p)


# ═══════════════════════════════════════════════════════════════════════════════
# A. image_scanner utility
# ═══════════════════════════════════════════════════════════════════════════════

class TestScanForProfileImage:

    # ── from bytes ────────────────────────────────────────────────────────────

    def test_blank_pdf_bytes_returns_false(self):
        assert scan_for_profile_image(_blank_pdf_bytes()) is False

    def test_large_image_pdf_bytes_returns_true(self):
        pdf = _pdf_with_large_image_bytes(width=200, height=200)
        assert scan_for_profile_image(pdf) is True

    def test_image_exactly_at_min_dim_returns_true(self):
        pdf = _pdf_with_large_image_bytes(width=_MIN_IMAGE_DIM, height=_MIN_IMAGE_DIM)
        assert scan_for_profile_image(pdf) is True

    def test_image_below_min_dim_returns_false(self):
        pdf = _pdf_with_tiny_image_bytes(width=_MIN_IMAGE_DIM - 1, height=_MIN_IMAGE_DIM - 1)
        assert scan_for_profile_image(pdf) is False

    def test_none_input_returns_none(self):
        assert scan_for_profile_image(None) is None

    def test_invalid_bytes_returns_none(self):
        assert scan_for_profile_image(b"not a pdf at all") is None

    # ── from file path ────────────────────────────────────────────────────────

    def test_blank_pdf_file_returns_false(self, tmp_path):
        path = _pdf_path(tmp_path, _blank_pdf_bytes())
        assert scan_for_profile_image(path) is False

    def test_image_pdf_file_returns_true(self, tmp_path):
        path = _pdf_path(tmp_path, _pdf_with_large_image_bytes())
        assert scan_for_profile_image(path) is True

    def test_nonexistent_path_returns_none(self):
        assert scan_for_profile_image("/nonexistent/path/resume.pdf") is None

    # ── image size thresholds ─────────────────────────────────────────────────

    def test_wide_but_short_image_not_flagged(self):
        # Wide banner/logo — height below threshold
        pdf = _pdf_with_large_image_bytes(width=300, height=_MIN_IMAGE_DIM - 1)
        assert scan_for_profile_image(pdf) is False

    def test_tall_but_narrow_image_not_flagged(self):
        # Narrow sidebar element — width below threshold
        pdf = _pdf_with_large_image_bytes(width=_MIN_IMAGE_DIM - 1, height=300)
        assert scan_for_profile_image(pdf) is False

    def test_square_profile_photo_flagged(self):
        pdf = _pdf_with_large_image_bytes(width=150, height=150)
        assert scan_for_profile_image(pdf) is True


class TestScanForProfileImageFromParsed:

    def test_precomputed_true_flag(self):
        parsed = {'has_profile_image': True}
        assert scan_for_profile_image_from_parsed(parsed) is True

    def test_precomputed_false_flag(self):
        parsed = {'has_profile_image': False}
        assert scan_for_profile_image_from_parsed(parsed) is False

    def test_precomputed_flag_takes_priority_over_bytes(self):
        # Even if bytes would say "no image", the flag wins
        parsed = {
            'has_profile_image': True,
            'file_bytes': _blank_pdf_bytes(),
        }
        assert scan_for_profile_image_from_parsed(parsed) is True

    def test_bytes_used_when_no_flag(self):
        parsed = {'file_bytes': _blank_pdf_bytes()}
        assert scan_for_profile_image_from_parsed(parsed) is False

    def test_bytes_with_image_detected(self):
        parsed = {'file_bytes': _pdf_with_large_image_bytes()}
        assert scan_for_profile_image_from_parsed(parsed) is True

    def test_file_path_used_when_no_flag_no_bytes(self, tmp_path):
        path   = _pdf_path(tmp_path, _blank_pdf_bytes())
        parsed = {'file_path': path}
        assert scan_for_profile_image_from_parsed(parsed) is False

    def test_file_path_with_image_detected(self, tmp_path):
        path   = _pdf_path(tmp_path, _pdf_with_large_image_bytes())
        parsed = {'file_path': path}
        assert scan_for_profile_image_from_parsed(parsed) is True

    def test_no_source_returns_none(self):
        assert scan_for_profile_image_from_parsed({}) is None

    def test_none_flag_falls_through_to_bytes(self):
        parsed = {
            'has_profile_image': None,
            'file_bytes': _blank_pdf_bytes(),
        }
        assert scan_for_profile_image_from_parsed(parsed) is False

    def test_nonexistent_path_returns_none(self):
        parsed = {'file_path': '/no/such/file.pdf'}
        assert scan_for_profile_image_from_parsed(parsed) is None

    def test_non_pdf_path_returns_none(self, tmp_path):
        docx = tmp_path / "resume.docx"
        docx.write_bytes(b"PK fake docx")
        parsed = {'file_path': str(docx)}
        assert scan_for_profile_image_from_parsed(parsed) is None


# ═══════════════════════════════════════════════════════════════════════════════
# B. MC-07 inside score_identity_contact
# ═══════════════════════════════════════════════════════════════════════════════

def _parsed_mc(has_profile_image=None, **kwargs):
    """Minimal parsed dict wired to MC-07 via has_profile_image flag."""
    base = {
        'contact_info': {
            'name':     kwargs.get('name', 'Akshat Mehta'),
            'email':    kwargs.get('email', 'akshat@gmail.com'),
            'phone':    kwargs.get('phone', '+919876543210'),
            'linkedin': kwargs.get('linkedin', 'linkedin.com/in/akshat'),
            'github':   kwargs.get('github',   'github.com/akshat2107'),
        },
        'raw_text': kwargs.get('raw_text', 'Mumbai, India'),
        'skills':   [],
    }
    if has_profile_image is not None:
        base['has_profile_image'] = has_profile_image
    return base


class TestMC07InsideScorer:

    # ── no image → 1 pt ───────────────────────────────────────────────────────

    def test_no_image_adds_1_pt(self):
        r = score_identity_contact(_parsed_mc(has_profile_image=False))
        assert r['sub_scores']['no_profile_image'] == 1.0

    def test_no_image_bonus_message(self):
        r = score_identity_contact(_parsed_mc(has_profile_image=False))
        assert any("No profile image" in b for b in r['bonuses'])

    # ── image detected → 0 pt ─────────────────────────────────────────────────

    def test_image_detected_adds_0_pt(self):
        r = score_identity_contact(_parsed_mc(has_profile_image=True))
        assert r['sub_scores']['no_profile_image'] == 0.0

    def test_image_detected_adds_penalty(self):
        r = score_identity_contact(_parsed_mc(has_profile_image=True))
        assert any("MC-07" in p for p in r['penalties'])

    def test_image_detected_penalty_mentions_ats(self):
        r = score_identity_contact(_parsed_mc(has_profile_image=True))
        assert any("ATS" in p for p in r['penalties'])

    # ── no source (None) → benefit of the doubt → 1 pt ───────────────────────

    def test_no_source_gives_benefit_of_doubt(self):
        r = score_identity_contact(_parsed_mc(has_profile_image=None))
        assert r['sub_scores']['no_profile_image'] == 1.0

    def test_empty_parsed_no_source_gives_1_pt(self):
        r = score_identity_contact({'contact_info': {}, 'raw_text': '', 'skills': []})
        assert r['sub_scores']['no_profile_image'] == 1.0

    # ── score impact ──────────────────────────────────────────────────────────

    def test_perfect_resume_without_image_scores_7(self):
        r = score_identity_contact(_parsed_mc(has_profile_image=False))
        assert r['score'] == 7.0

    def test_perfect_resume_with_image_scores_6(self):
        r = score_identity_contact(_parsed_mc(has_profile_image=True))
        assert r['score'] == 6.0

    def test_score_with_image_is_1_less_than_without(self):
        with_img    = score_identity_contact(_parsed_mc(has_profile_image=True))
        without_img = score_identity_contact(_parsed_mc(has_profile_image=False))
        assert without_img['score'] - with_img['score'] == pytest.approx(1.0)

    def test_score_never_exceeds_max(self):
        r = score_identity_contact(_parsed_mc(has_profile_image=False))
        assert r['score'] <= r['max_score']

    # ── module metadata ───────────────────────────────────────────────────────

    def test_max_score_is_7(self):
        r = score_identity_contact(_parsed_mc())
        assert r['max_score'] == 7
        assert r['max'] == 7

    def test_sub_scores_has_no_profile_image_key(self):
        r = score_identity_contact(_parsed_mc())
        assert 'no_profile_image' in r['sub_scores']

    def test_sub_scores_has_all_7_keys(self):
        r = score_identity_contact(_parsed_mc())
        expected = {'name', 'email', 'phone', 'linkedin', 'github',
                    'location', 'no_profile_image'}
        assert set(r['sub_scores'].keys()) == expected

    # ── real PDF bytes integration ────────────────────────────────────────────

    def test_real_blank_pdf_bytes_scores_1_for_mc07(self):
        parsed = {
            'contact_info': {
                'name': 'Akshat Mehta', 'email': 'akshat@gmail.com',
                'phone': '+919876543210', 'linkedin': 'linkedin.com/in/akshat',
                'github': 'github.com/akshat',
            },
            'raw_text':   'Mumbai, India',
            'skills':     [],
            'file_bytes': _blank_pdf_bytes(),
        }
        r = score_identity_contact(parsed)
        assert r['sub_scores']['no_profile_image'] == 1.0

    def test_real_image_pdf_bytes_scores_0_for_mc07(self):
        parsed = {
            'contact_info': {
                'name': 'Akshat Mehta', 'email': 'akshat@gmail.com',
                'phone': '+919876543210', 'linkedin': 'linkedin.com/in/akshat',
                'github': 'github.com/akshat',
            },
            'raw_text':   'Mumbai, India',
            'skills':     [],
            'file_bytes': _pdf_with_large_image_bytes(200, 200),
        }
        r = score_identity_contact(parsed)
        assert r['sub_scores']['no_profile_image'] == 0.0
        assert any("MC-07" in p for p in r['penalties'])
