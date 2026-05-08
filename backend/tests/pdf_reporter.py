"""
PDF Test Report Generator
==========================
Generates a styled PDF report for each pytest test session.
Reports are saved to:  backend/unit-test-cases-result/<module>_<timestamp>.pdf

Usage (automatic via conftest.py plugin):
    pytest tests/unit/test_mc_module.py
    pytest tests/unit/test_ss_module.py
    pytest tests/unit/              # all modules → one PDF per session
"""

import os
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ── Output directory (relative to this file → backend/unit-test-cases-result) ─
_OUTPUT_DIR = Path(__file__).parent.parent / "unit-test-cases-result"
_OUTPUT_DIR.mkdir(exist_ok=True)

# ── Brand colours ─────────────────────────────────────────────────────────────
C_DARK      = colors.HexColor("#0f172a")   # slate-900
C_HEADER_BG = colors.HexColor("#1e293b")   # slate-800
C_PASS      = colors.HexColor("#16a34a")   # green-600
C_FAIL      = colors.HexColor("#dc2626")   # red-600
C_SKIP      = colors.HexColor("#d97706")   # amber-600
C_LIGHT_ROW = colors.HexColor("#f8fafc")   # slate-50
C_ALT_ROW   = colors.HexColor("#f1f5f9")   # slate-100
C_BORDER    = colors.HexColor("#cbd5e1")   # slate-300
C_ACCENT    = colors.HexColor("#6366f1")   # indigo-500

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm


# ── Paragraph styles ──────────────────────────────────────────────────────────

def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title",
            parent=base["Normal"],
            fontSize=20,
            textColor=colors.white,
            alignment=TA_LEFT,
            fontName="Helvetica-Bold",
            spaceAfter=2,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            parent=base["Normal"],
            fontSize=10,
            textColor=colors.HexColor("#94a3b8"),
            alignment=TA_LEFT,
            fontName="Helvetica",
        ),
        "section": ParagraphStyle(
            "section",
            parent=base["Normal"],
            fontSize=11,
            textColor=C_DARK,
            fontName="Helvetica-Bold",
            spaceBefore=8,
            spaceAfter=4,
        ),
        "cell": ParagraphStyle(
            "cell",
            parent=base["Normal"],
            fontSize=8,
            textColor=C_DARK,
            fontName="Helvetica",
            leading=11,
            wordWrap="LTR",
        ),
        "cell_bold": ParagraphStyle(
            "cell_bold",
            parent=base["Normal"],
            fontSize=8,
            textColor=C_DARK,
            fontName="Helvetica-Bold",
            leading=11,
        ),
        "footer": ParagraphStyle(
            "footer",
            parent=base["Normal"],
            fontSize=7,
            textColor=colors.HexColor("#94a3b8"),
            alignment=TA_CENTER,
            fontName="Helvetica",
        ),
        "stat_label": ParagraphStyle(
            "stat_label",
            parent=base["Normal"],
            fontSize=8,
            textColor=colors.HexColor("#64748b"),
            alignment=TA_CENTER,
            fontName="Helvetica",
        ),
        "stat_value": ParagraphStyle(
            "stat_value",
            parent=base["Normal"],
            fontSize=18,
            textColor=C_DARK,
            alignment=TA_CENTER,
            fontName="Helvetica-Bold",
        ),
    }


# ── Data structures ───────────────────────────────────────────────────────────

class TestResult:
    __slots__ = ("node_id", "class_name", "test_name", "outcome", "duration", "message")

    def __init__(self, node_id, outcome, duration=0.0, message=""):
        self.node_id   = node_id
        self.outcome   = outcome      # "passed" | "failed" | "skipped" | "error"
        self.duration  = duration
        self.message   = message

        # parse class_name + test_name from node_id
        # e.g.  tests/unit/test_mc_module.py::TestMC01Name::test_first_last_scores_1
        parts = node_id.split("::")
        if len(parts) >= 3:
            self.class_name = parts[-2]
            self.test_name  = parts[-1]
        elif len(parts) == 2:
            self.class_name = ""
            self.test_name  = parts[-1]
        else:
            self.class_name = ""
            self.test_name  = node_id


# ── PDF builder ───────────────────────────────────────────────────────────────

def generate_pdf(
    results: List[TestResult],
    session_name: str,
    output_path: Optional[Path] = None,
) -> Path:
    """
    Build and save the PDF report.

    Args:
        results:      list of TestResult objects
        session_name: e.g. "test_mc_module" or "unit"
        output_path:  override default path (used in tests)

    Returns the Path of the saved PDF.
    """
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    name = re.sub(r"[^\w\-]", "_", session_name)
    path = output_path or (_OUTPUT_DIR / f"{name}_{ts}.pdf")

    passed  = [r for r in results if r.outcome == "passed"]
    failed  = [r for r in results if r.outcome == "failed"]
    skipped = [r for r in results if r.outcome in ("skipped", "error")]
    total   = len(results)
    rate    = round(len(passed) / total * 100) if total else 0

    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN,  bottomMargin=MARGIN,
    )

    st    = _styles()
    story = []

    # ── Header banner ─────────────────────────────────────────────────────────
    header_data = [[
        Paragraph(f"Test Report — {name.replace('_', ' ').title()}", st["title"]),
        Paragraph(
            f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M:%S')}",
            ParagraphStyle("hdr_right", parent=st["subtitle"],
                           alignment=TA_RIGHT, textColor=colors.HexColor("#94a3b8")),
        ),
    ]]
    header_tbl = Table(header_data, colWidths=[PAGE_W * 0.6 - MARGIN, PAGE_W * 0.4 - MARGIN])
    header_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), C_HEADER_BG),
        ("TOPPADDING",   (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 12),
        ("LEFTPADDING",  (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("ROUNDEDCORNERS", [4]),
    ]))
    story.append(header_tbl)
    story.append(Spacer(1, 6 * mm))

    # ── Summary stat cards ────────────────────────────────────────────────────
    stat_card_style = TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), C_LIGHT_ROW),
        ("BOX",           (0, 0), (-1, -1), 0.5, C_BORDER),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ])

    def _stat_card(label, value, colour):
        tbl = Table(
            [[Paragraph(str(value), ParagraphStyle(
                "sv", parent=st["stat_value"], textColor=colour))],
             [Paragraph(label, st["stat_label"])]],
            colWidths=[40 * mm],
        )
        tbl.setStyle(stat_card_style)
        return tbl

    cards = Table([[
        _stat_card("TOTAL",   total,          C_DARK),
        _stat_card("PASSED",  len(passed),    C_PASS),
        _stat_card("FAILED",  len(failed),    C_FAIL if failed else C_PASS),
        _stat_card("SKIPPED", len(skipped),   C_SKIP if skipped else C_DARK),
        _stat_card("PASS RATE", f"{rate}%",   C_PASS if rate == 100 else (C_SKIP if rate >= 70 else C_FAIL)),
    ]], colWidths=[40 * mm] * 5)
    cards.setStyle(TableStyle([
        ("ALIGN",  (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(cards)
    story.append(Spacer(1, 6 * mm))

    # ── Per-class grouped tables ──────────────────────────────────────────────
    # Group results by class_name
    groups: dict = {}
    for r in results:
        groups.setdefault(r.class_name or "Ungrouped", []).append(r)

    col_w = [PAGE_W - 2 * MARGIN - 28 * mm - 20 * mm - 18 * mm,
             28 * mm, 20 * mm, 18 * mm]

    for class_name, group_results in groups.items():
        g_pass = sum(1 for r in group_results if r.outcome == "passed")
        g_total = len(group_results)
        story.append(Paragraph(
            f"{class_name}   <font color='#{_hex(C_PASS)}'>✓ {g_pass}</font>"
            f" / {g_total}",
            st["section"],
        ))
        story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=3))

        rows = [[
            Paragraph("Test Name",   st["cell_bold"]),
            Paragraph("Outcome",     st["cell_bold"]),
            Paragraph("Duration",    st["cell_bold"]),
            Paragraph("Detail",      st["cell_bold"]),
        ]]

        for i, r in enumerate(group_results):
            outcome_colour = {
                "passed":  C_PASS,
                "failed":  C_FAIL,
                "skipped": C_SKIP,
                "error":   C_FAIL,
            }.get(r.outcome, C_DARK)

            outcome_text = {
                "passed":  "PASS",
                "failed":  "FAIL",
                "skipped": "SKIP",
                "error":   "ERR",
            }.get(r.outcome, r.outcome.upper())

            bg = C_LIGHT_ROW if i % 2 == 0 else C_ALT_ROW

            detail = r.message[:120] + "…" if len(r.message) > 120 else r.message

            rows.append([
                Paragraph(r.test_name.replace("_", " "), st["cell"]),
                Paragraph(
                    f'<font color="#{_hex(outcome_colour)}"><b>{outcome_text}</b></font>',
                    ParagraphStyle("oc", parent=st["cell"], alignment=TA_CENTER),
                ),
                Paragraph(
                    f"{r.duration * 1000:.1f} ms",
                    ParagraphStyle("dur", parent=st["cell"], alignment=TA_RIGHT),
                ),
                Paragraph(detail or "—", st["cell"]),
            ])

        tbl = Table(rows, colWidths=col_w, repeatRows=1)
        row_count = len(rows)
        tbl_style = [
            # Header row
            ("BACKGROUND",    (0, 0), (-1, 0), C_HEADER_BG),
            ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
            ("TOPPADDING",    (0, 0), (-1, 0), 6),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
            ("LEFTPADDING",   (0, 0), (-1, -1), 6),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
            ("TOPPADDING",    (0, 1), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("GRID",          (0, 0), (-1, -1), 0.3, C_BORDER),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_LIGHT_ROW, C_ALT_ROW]),
        ]

        # Highlight failed rows in light red
        for idx, r in enumerate(group_results, start=1):
            if r.outcome in ("failed", "error"):
                tbl_style.append(
                    ("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#fef2f2"))
                )

        tbl.setStyle(TableStyle(tbl_style))
        story.append(tbl)
        story.append(Spacer(1, 5 * mm))

    # ── Failed details section ────────────────────────────────────────────────
    if failed:
        story.append(Paragraph("Failure Details", st["section"]))
        story.append(HRFlowable(width="100%", thickness=0.5, color=C_FAIL, spaceAfter=4))
        for r in failed:
            story.append(Paragraph(
                f'<font color="#{_hex(C_FAIL)}"><b>✗</b></font>  {r.node_id}',
                ParagraphStyle("fail_id", parent=st["cell_bold"], fontSize=8),
            ))
            if r.message:
                msg = r.message.replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(
                    msg[:600],
                    ParagraphStyle("fail_msg", parent=st["cell"],
                                   textColor=colors.HexColor("#7f1d1d"),
                                   backColor=colors.HexColor("#fef2f2"),
                                   leftIndent=12, borderPad=4),
                ))
            story.append(Spacer(1, 3 * mm))

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 4 * mm))
    story.append(HRFlowable(width="100%", thickness=0.3, color=C_BORDER))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        f"ATS Resume Agent · BRD Module Test Suite · {datetime.now().strftime('%Y-%m-%d')}",
        st["footer"],
    ))

    doc.build(story)
    return path


def _hex(colour) -> str:
    """Convert ReportLab Color to hex string (without #)."""
    r = int(colour.red   * 255)
    g = int(colour.green * 255)
    b = int(colour.blue  * 255)
    return f"{r:02x}{g:02x}{b:02x}"
