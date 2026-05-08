"""
PDF Report pytest plugin.
Auto-registered via conftest.py — do not import directly.

After every pytest session this plugin:
  1. Collects all test outcomes (pass/fail/skip/error)
  2. Derives a report name from the paths that were collected
  3. Calls pdf_reporter.generate_pdf() to produce the PDF
  4. Prints the output path to the terminal
"""

import re
from pathlib import Path
from typing import Dict, List

import pytest

from tests.pdf_reporter import TestResult, generate_pdf


def _derive_session_name(items) -> str:
    """
    Build a human-readable name from the collected test items.
    - Single test file → "test_mc_module"
    - Multiple files   → "unit" or "mixed"
    """
    if not items:
        return "unknown"

    files = {Path(item.fspath).stem for item in items}
    if len(files) == 1:
        return files.pop()

    # All from same directory?
    dirs = {Path(item.fspath).parent.name for item in items}
    if len(dirs) == 1:
        return dirs.pop()

    return "mixed"


class PDFReportPlugin:
    """Pytest plugin: collects results and generates a PDF at session end."""

    def __init__(self):
        self._results: Dict[str, TestResult] = {}
        self._items: List = []

    # ── Collection ─────────────────────────────────────────────────────────

    def pytest_collection_finish(self, session):
        self._items = list(session.items)

    # ── Per-test outcome hooks ─────────────────────────────────────────────

    def pytest_runtest_logreport(self, report):
        """Called for setup, call, and teardown phases."""
        if report.when != "call":
            # Capture setup errors too
            if report.when == "setup" and report.failed:
                self._results[report.nodeid] = TestResult(
                    node_id  = report.nodeid,
                    outcome  = "error",
                    duration = getattr(report, "duration", 0.0),
                    message  = self._extract_message(report),
                )
            return

        outcome = "passed" if report.passed else (
            "failed"  if report.failed  else "skipped"
        )
        self._results[report.nodeid] = TestResult(
            node_id  = report.nodeid,
            outcome  = outcome,
            duration = getattr(report, "duration", 0.0),
            message  = self._extract_message(report) if not report.passed else "",
        )

    # ── Session end ────────────────────────────────────────────────────────

    def pytest_sessionfinish(self, session, exitstatus):
        if not self._results:
            return

        # Preserve collection order
        ordered = []
        seen = set()
        for item in self._items:
            nid = item.nodeid
            if nid in self._results and nid not in seen:
                ordered.append(self._results[nid])
                seen.add(nid)
        # Append any results not in items (e.g. setup errors)
        for nid, r in self._results.items():
            if nid not in seen:
                ordered.append(r)

        name = _derive_session_name(self._items)
        pdf_path = generate_pdf(ordered, session_name=name)

        passed  = sum(1 for r in ordered if r.outcome == "passed")
        failed  = sum(1 for r in ordered if r.outcome == "failed")
        total   = len(ordered)

        print(f"\n{'-' * 60}")
        print(f"  PDF report saved: {pdf_path}")
        print(f"  Results: {passed}/{total} passed"
              + (f"  |  {failed} FAILED" if failed else ""))
        print(f"{'-' * 60}")

    # ── Helpers ────────────────────────────────────────────────────────────

    @staticmethod
    def _extract_message(report) -> str:
        if hasattr(report, "longreprtext"):
            return report.longreprtext[:400]
        if hasattr(report, "longrepr"):
            try:
                return str(report.longrepr)[:400]
            except Exception:
                pass
        return ""
