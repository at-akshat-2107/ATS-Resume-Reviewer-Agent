"""
BRD Modules package.
Each module is self-contained and exposes a single scoring function.
All shared constants and helpers live in shared.py.
"""

from .mc_module import score_identity_contact
from .ss_module import score_summary_section
from .sp_module import score_section_presence
from .fr_module import score_formatting_readability
from .ld_module import score_length_density
from .pv_module import score_project_validation
from .ec_module import score_education_certification
from .ct_module import score_consistency_truthfulness
from .jd_module import score_jd_fit
from .wq_module import score_writing_quality
from .im_module import score_impact_metrics
from .ap_module import score_ats_parsing_safety
from .cs_module import score_career_signals
from .td_module import score_technical_depth
from .sk_module import score_skills_section

__all__ = [
    'score_identity_contact',
    'score_summary_section',
    'score_section_presence',
    'score_formatting_readability',
    'score_length_density',
    'score_project_validation',
    'score_education_certification',
    'score_consistency_truthfulness',
    'score_jd_fit',
    'score_writing_quality',
    'score_impact_metrics',
    'score_ats_parsing_safety',
    'score_career_signals',
    'score_technical_depth',
    'score_skills_section',
]
