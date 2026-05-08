from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any


class SectionBreakdown(BaseModel):
    section: str
    score: float
    max_score: float
    reason: str
    suggestions: List[str]


class ATSScoreResponse(BaseModel):
    resume_id: int
    overall_score: float = Field(..., ge=0, le=100)
    grade: str  # A, B, C, D, F
    breakdown: List[SectionBreakdown]
    strengths: List[str]
    weaknesses: List[str]
    top_suggestions: List[str]
    keyword_match_rate: float
    matched_keywords: List[str]
    missing_keywords: List[str]


class ParsedResume(BaseModel):
    resume_id: int
    raw_text: str
    sections: Dict[str, Any]
    contact_info: Dict[str, Optional[str]]
    skills: List[str]
    experience_years: Optional[float]


class ImprovementSuggestion(BaseModel):
    section: str
    issue: str
    suggestion: str
    priority: str  # high, medium, low


class RewrittenSection(BaseModel):
    section: str
    original: str
    improved: str


class ImproveResumeResponse(BaseModel):
    resume_id: int
    suggestions: List[ImprovementSuggestion]
    rewritten_sections: List[RewrittenSection]
    improved_summary: Optional[str]
    added_keywords: List[str]
    overall_improvement_score: float
