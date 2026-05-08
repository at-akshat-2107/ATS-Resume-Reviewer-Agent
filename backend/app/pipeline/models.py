"""
Typed pipeline state models — Pydantic v2.

Every piece of data flowing between agents is a validated Pydantic model,
not a plain dict.  This eliminates KeyError surprises, enables IDE
auto-complete, and makes pipeline state self-documenting.

Model hierarchy
───────────────
  PipelineRequest          ← inputs
  ├─ ParsedResume          ← Agent 1 (Parser)
  ├─ JDAnalysis            ← Agent 2 (JD Analyzer)
  ├─ GapAnalysis           ← Agent 3 (Gap Analysis)
  ├─ ATSScore              ← Agent 4 (Scorer)
  │   ├─ ScoreBreakdown
  │   ├─ CategoryScore[]
  │   └─ Suggestion[]
  ├─ ImprovementResult     ← Agent 5 (Improvement)
  └─ PipelineResult        ← final response

  RewriteResult            ← Agent 6 (Rewriter) — used by /improve endpoints
"""
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


# ── BRD-specific models ───────────────────────────────────────────────────────

class BRDModuleResult(BaseModel):
    """Result for a single BRD module (MC, SP, FR, LD, PV, EC, CT, JD)."""
    module_id:   str
    module_name: str
    score:       float
    max_score:   int
    flags:       List[str] = Field(default_factory=list)
    bonuses:     List[str] = Field(default_factory=list)
    penalties:   List[str] = Field(default_factory=list)


class SmartSummary(BaseModel):
    """BRD Module 8 — recruiter-style ATS readiness summary."""
    ats_readiness_level:   str              # "Strong fit" | "Moderate fit" | "Needs improvement" | "High risk for ATS rejection"
    top_strengths:         List[str] = Field(default_factory=list)   # up to 5
    top_risks:             List[str] = Field(default_factory=list)   # up to 5
    missing_keywords:      List[str] = Field(default_factory=list)   # role-aware missing KWs
    rewrite_opportunities: List[str] = Field(default_factory=list)   # top 5 rewrites
    non_ats_elements:      List[str] = Field(default_factory=list)   # pictures, emojis, etc.
    overall_assessment:    str = ""


# ── Sub-models ────────────────────────────────────────────────────────────────

class ContactInfo(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    linkedin: str = ""
    github: str = ""


class ExperienceEntry(BaseModel):
    title: str = ""
    company: str = ""
    dates: str = ""
    bullets: List[str] = Field(default_factory=list)


class EducationEntry(BaseModel):
    institution: str = ""
    degree: str = ""
    year: str = ""
    details: str = ""


class ScoreBreakdown(BaseModel):
    structure: int = 0
    experience: int = 0
    skills: int = 0
    content: int = 0
    readability: int = 0


class CategoryScore(BaseModel):
    category: str
    label: str
    score: int
    max: int
    reasons: List[str] = Field(default_factory=list)
    bonuses: List[str] = Field(default_factory=list)
    penalties: List[str] = Field(default_factory=list)
    sub_scores: Dict[str, Any] = Field(default_factory=dict)


class Suggestion(BaseModel):
    section: str = "General"
    issue: str
    suggestion: str = ""
    priority: Literal["high", "medium", "low"] = "medium"
    before: Optional[str] = None
    after: Optional[str] = None
    tip: Optional[str] = None


class ImprovementSuggestion(BaseModel):
    section: str
    issue: str
    suggestion: str
    priority: Literal["high", "medium", "low"] = "medium"


class RewrittenSection(BaseModel):
    section: str
    original: str
    improved: str


# ── Agent output models ───────────────────────────────────────────────────────

class ParsedResume(BaseModel):
    """Output of the Parser Agent."""
    raw_text: str
    sections: Dict[str, str] = Field(default_factory=dict)
    contact_info: ContactInfo = Field(default_factory=ContactInfo)
    skills: List[str] = Field(default_factory=list)
    experience: List[ExperienceEntry] = Field(default_factory=list)
    education: List[EducationEntry] = Field(default_factory=list)
    projects: str = ""
    certifications: str = ""
    experience_years: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """Backward-compatible dict conversion for legacy code paths."""
        return self.model_dump()


class JDAnalysis(BaseModel):
    """Output of the JD Analyzer Agent."""
    required_skills: List[str] = Field(default_factory=list)
    nice_to_have: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    role_level: str = "not_specified"
    domain: str = "other"
    all_keywords: List[str] = Field(default_factory=list)

    @classmethod
    def empty(cls) -> "JDAnalysis":
        return cls()


class GapAnalysis(BaseModel):
    """Output of the Gap Analysis Agent."""
    matched_keywords: List[str] = Field(default_factory=list)
    missing_keywords: List[str] = Field(default_factory=list)
    match_rate: float = 0.0
    keyword_score: float = 0.0
    weak_areas: List[str] = Field(default_factory=list)
    matched_required: List[str] = Field(default_factory=list)
    missing_required: List[str] = Field(default_factory=list)
    matched_tools: List[str] = Field(default_factory=list)
    missing_tools: List[str] = Field(default_factory=list)

    @classmethod
    def empty(cls) -> "GapAnalysis":
        return cls()


class ATSScore(BaseModel):
    """Output of the ATS Scorer Agent (BRD-extended)."""
    overall_score: float
    rule_score: float
    llm_score: Optional[float] = None
    llm_available: bool = False
    grade: str
    breakdown: ScoreBreakdown = Field(default_factory=ScoreBreakdown)
    categories: List[CategoryScore] = Field(default_factory=list)
    reasons: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    structured_suggestions: List[Suggestion] = Field(default_factory=list)
    top_suggestions: List[str] = Field(default_factory=list)
    # BRD-specific fields
    brd_modules: List[BRDModuleResult] = Field(default_factory=list)
    smart_summary: Optional[SmartSummary] = None
    ats_readiness_level: str = ""
    jd_provided: bool = False


class ImprovementResult(BaseModel):
    """Output of the Improvement Agent."""
    suggestions: List[ImprovementSuggestion] = Field(default_factory=list)
    missing_keywords: List[str] = Field(default_factory=list)
    structural_issues: List[str] = Field(default_factory=list)
    overall_feedback: str = ""


class RewriteResult(BaseModel):
    """Output of the Rewriter Agent."""
    rewritten_sections: List[RewrittenSection] = Field(default_factory=list)
    improved_summary: str = ""
    added_keywords: List[str] = Field(default_factory=list)
    improvement_notes: str = ""
    overall_improvement_score: float = 0.0


# ── Pipeline I/O ─────────────────────────────────────────────────────────────

class PipelineRequest(BaseModel):
    """Input to the ATSPipeline orchestrator."""
    resume_path: str
    job_description: str = ""
    request_id: str

    @property
    def has_jd(self) -> bool:
        return bool(self.job_description and self.job_description.strip())


class PipelineResult(BaseModel):
    """Aggregated output from the full 5-agent pipeline."""
    request_id: str
    resume_id: Optional[int] = None
    ats_score: ATSScore
    improvement: ImprovementResult
    gap_analysis: Optional[GapAnalysis] = None
    jd_analysis: Optional[JDAnalysis] = None
    processing_time_ms: int = 0


# ── API response schema ───────────────────────────────────────────────────────

class AnalysisResponse(BaseModel):
    """
    Public API response — what the frontend receives.
    Flattens PipelineResult into one clean payload.
    """
    request_id: str
    resume_id: Optional[int]
    processing_time_ms: int

    # Scores
    score: float
    rule_score: float
    llm_score: Optional[float]
    llm_available: bool
    grade: str
    breakdown: ScoreBreakdown
    categories: List[CategoryScore]

    # XAI
    reasons: List[str]
    strengths: List[str]
    weaknesses: List[str]
    structured_suggestions: List[Suggestion]
    suggestions: List[str]

    # Keyword / gap data
    keyword_match_rate: float
    matched_keywords: List[str]
    missing_keywords: List[str]
    weak_areas: List[str]
    keyword_score: float

    # JD metadata
    jd_role_level: str
    jd_domain: str
    jd_required_skills: List[str]
    jd_nice_to_have: List[str]

    # Improvement
    overall_feedback: str

    # BRD extended fields
    brd_modules: List[BRDModuleResult] = Field(default_factory=list)
    smart_summary: Optional[SmartSummary] = None
    ats_readiness_level: str = ""
    jd_provided: bool = False

    @classmethod
    def from_pipeline_result(cls, result: PipelineResult) -> "AnalysisResponse":
        s    = result.ats_score
        imp  = result.improvement
        gap  = result.gap_analysis or GapAnalysis.empty()
        jd   = result.jd_analysis  or JDAnalysis.empty()

        flat_suggestions = [
            sug.suggestion
            for sug in imp.suggestions
            if sug.suggestion
        ][:8]

        return cls(
            request_id           = result.request_id,
            resume_id            = result.resume_id,
            processing_time_ms   = result.processing_time_ms,
            score                = s.overall_score,
            rule_score           = s.rule_score,
            llm_score            = s.llm_score,
            llm_available        = s.llm_available,
            grade                = s.grade,
            breakdown            = s.breakdown,
            categories           = s.categories,
            reasons              = s.reasons[:10],
            strengths            = s.strengths,
            weaknesses           = s.weaknesses,
            structured_suggestions = s.structured_suggestions,
            suggestions          = flat_suggestions,
            keyword_match_rate   = gap.match_rate,
            matched_keywords     = gap.matched_keywords,
            missing_keywords     = gap.missing_keywords,
            weak_areas           = gap.weak_areas,
            keyword_score        = gap.keyword_score,
            jd_role_level        = jd.role_level,
            jd_domain            = jd.domain,
            jd_required_skills   = jd.required_skills,
            jd_nice_to_have      = jd.nice_to_have,
            overall_feedback     = imp.overall_feedback,
            # BRD fields
            brd_modules          = s.brd_modules,
            smart_summary        = s.smart_summary,
            ats_readiness_level  = s.ats_readiness_level,
            jd_provided          = s.jd_provided,
        )
