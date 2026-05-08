"""
Parser Agent  (Agent 1 of 5)
=============================
Extracts text from a PDF and returns a typed ParsedResume model.

No LLM is used — pure rule-based extraction (faster, cheaper, more reliable
for structured data like contact info, section boundaries, date ranges).
The LLM client is accepted in the constructor for interface consistency but
is not called; set it to None when testing without an LLM.
"""
import datetime
import re
from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent
from app.core.exceptions import ParserError
from app.core.logging import get_logger
from app.infrastructure.llm.client import LLMClient
from app.pipeline.models import (
    ContactInfo,
    EducationEntry,
    ExperienceEntry,
    ParsedResume,
)
from app.services.pdf_service import extract_text_from_pdf
from app.utils.text_cleaner import (
    clean_text,
    extract_emails,
    extract_github,
    extract_linkedin,
    extract_phones,
)

logger = get_logger(__name__)

# ── Section header patterns ───────────────────────────────────────────────────

SECTION_PATTERNS = {
    "summary":        r"(professional\s+summary|summary|objective|profile|about\s+me)",
    "skills":         r"(skills|technical\s+skills|core\s+competencies|technologies|expertise)",
    "experience":     r"(work\s+experience|experience|employment|work\s+history|professional\s+experience)",
    "education":      r"(education|academic|qualifications|degrees?)",
    "projects":       r"(projects?|personal\s+projects?|key\s+projects?)",
    "certifications": r"(certifications?|certificates?|licenses?|credentials?)",
    "awards":         r"(awards?|honors?|achievements?|recognition)",
    "languages":      r"(languages?|spoken\s+languages?)",
}


# ── Pure functions (testable without agent instance) ──────────────────────────

def detect_section_boundaries(text: str) -> Dict[str, str]:
    lines = text.split("\n")
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"

    for line in lines:
        stripped = line.strip()
        matched = _match_section_header(stripped)
        if matched:
            current = matched
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)

    return {k: "\n".join(v).strip() for k, v in sections.items()}


def _match_section_header(line: str) -> Optional[str]:
    if len(line) < 3 or len(line) > 60:
        return None
    clean = re.sub(r"[^a-zA-Z\s]", "", line).strip()
    for section, pattern in SECTION_PATTERNS.items():
        if re.fullmatch(pattern, clean, re.IGNORECASE):
            return section
    return None


def extract_contact_info(header_text: str, full_text: str) -> ContactInfo:
    search = header_text or full_text[:500]
    emails  = extract_emails(search) or extract_emails(full_text)
    phones  = extract_phones(search) or extract_phones(full_text)

    name = None
    for line in header_text.split("\n"):
        line = line.strip()
        if line and not re.search(r"@|\d{10}", line):
            name = line
            break

    return ContactInfo(
        name     = name or "",
        email    = emails[0] if emails else "",
        phone    = phones[0] if phones else "",
        linkedin = extract_linkedin(full_text) or "",
        github   = extract_github(full_text) or "",
    )


def extract_skills(skills_text: str) -> List[str]:
    if not skills_text:
        return []
    raw = re.split(r"[,|•\n\t/]+", skills_text)
    skills = []
    for item in raw:
        item = item.strip(" •-*\t")
        if 2 <= len(item) <= 50:
            skills.append(item)
    return list(dict.fromkeys(skills))


def extract_experience_entries(experience_text: str) -> List[ExperienceEntry]:
    if not experience_text:
        return []

    entries = []
    blocks = re.split(r"\n(?=[A-Z][^\n]{5,60}\n)", experience_text)

    for block in blocks:
        if not block.strip():
            continue
        lines = [l.strip() for l in block.strip().split("\n") if l.strip()]
        if not lines:
            continue

        date_pattern = (
            r"(\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[\w\s,]*\d{4}|\d{4})"
            r"\s*[-–—to]+\s*"
            r"(present|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[\w\s,]*\d{4}|\d{4})"
        )
        dates = re.findall(date_pattern, block, re.IGNORECASE)
        date_str = f"{dates[0][0]} - {dates[0][1]}" if dates else ""
        bullets  = [l.lstrip("•-*▶▸→ ") for l in lines if re.match(r"^[•\-\*▶▸→]", l)]

        entries.append(ExperienceEntry(
            title   = lines[0] if lines else "",
            company = lines[1] if len(lines) > 1 else "",
            dates   = date_str,
            bullets = bullets,
        ))

    return entries


def extract_education_entries(education_text: str) -> List[EducationEntry]:
    if not education_text:
        return []

    entries = []
    blocks = re.split(r"\n(?=[A-Z])", education_text)

    for block in blocks:
        if not block.strip():
            continue
        lines = [l.strip() for l in block.strip().split("\n") if l.strip()]
        if not lines:
            continue

        year_match   = re.search(r"\b(19|20)\d{2}\b", block)
        degree_match = re.search(
            r"\b(B\.?S\.?|B\.?E\.?|B\.?Tech|M\.?S\.?|M\.?Tech|Ph\.?D|MBA|Bachelor|Master|Associate)\b",
            block, re.IGNORECASE,
        )
        entries.append(EducationEntry(
            institution = lines[0],
            degree      = degree_match.group(0) if degree_match else "",
            year        = year_match.group(0) if year_match else "",
            details     = " ".join(lines[1:]),
        ))

    return entries


def estimate_experience_years(entries: List[ExperienceEntry]) -> Optional[float]:
    total_months = 0
    current_year = datetime.datetime.now().year

    for entry in entries:
        years = re.findall(r"\b(19|20)(\d{2})\b", entry.dates)
        if len(years) >= 2:
            start = int("".join(years[0]))
            end   = int("".join(years[1]))
        elif len(years) == 1 and "present" in entry.dates.lower():
            start = int("".join(years[0]))
            end   = current_year
        else:
            continue
        total_months += (end - start) * 12

    return round(total_months / 12, 1) if total_months else None


# ── Agent class ───────────────────────────────────────────────────────────────

class ParserAgent(BaseAgent):
    """
    Agent 1: Extract and structure resume content from a PDF.
    No LLM calls — pure rule-based for speed and reliability.
    """

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        # llm is optional — parser never calls it
        if llm is not None:
            super().__init__(llm)
        else:
            self.llm    = None          # type: ignore[assignment]
            self.logger = logger

    def run(self, file_path: str) -> ParsedResume:
        self.logger.info(f"[ParserAgent] Parsing: {file_path}")
        try:
            raw_text = extract_text_from_pdf(file_path)
        except Exception as exc:
            raise ParserError(f"PDF extraction failed: {exc}") from exc

        sections   = detect_section_boundaries(raw_text)
        contact    = extract_contact_info(sections.get("header", ""), raw_text)
        skills     = extract_skills(sections.get("skills", ""))
        experience = extract_experience_entries(sections.get("experience", ""))
        education  = extract_education_entries(sections.get("education", ""))
        exp_years  = estimate_experience_years(experience)

        result = ParsedResume(
            raw_text        = raw_text,
            sections        = sections,
            contact_info    = contact,
            skills          = skills,
            experience      = experience,
            education       = education,
            projects        = sections.get("projects", ""),
            certifications  = sections.get("certifications", ""),
            experience_years = exp_years,
        )
        self.logger.info(
            f"[ParserAgent] Done — skills={len(skills)} "
            f"exp={len(experience)} edu={len(education)}"
        )
        return result


# ── Backward-compatible functional entry point ────────────────────────────────

def run_parser_agent(file_path: str) -> Dict[str, Any]:
    """
    Legacy entry point used by existing routes.
    Delegates to ParserAgent and returns a plain dict.
    """
    result = ParserAgent().run(file_path)
    return result.model_dump()
