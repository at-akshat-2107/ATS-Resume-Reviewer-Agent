"""
Unit tests for SK — Skills Section  (10 pts)
=============================================
Tests cover all 6 rules:
  SK-01  Skills section present (≥5)    : 2.0
  SK-02  Skills categorised             : 2.0
  SK-03  Count in ideal range (8–20)    : 1.5
  SK-04  Hard:soft ratio ≥70% hard      : 1.5
  SK-05  No obsolete technologies       : 1.5
  SK-06  Skills evidenced in exp/proj   : 1.5

Run with:
    cd backend
    pytest tests/unit/test_sk_module.py -v
"""

import pytest
from app.services.brd_modules.sk_module import score_skills_section, MAX


# ── Fixture helpers ───────────────────────────────────────────────────────────

HARD_SKILLS_IDEAL = [
    'Python', 'JavaScript', 'React', 'Node.js', 'Docker', 'AWS',
    'PostgreSQL', 'Redis', 'FastAPI', 'Git',
]

SOFT_SKILLS_HEAVY = [
    'Communication', 'Leadership', 'Teamwork', 'Problem Solving',
    'Adaptability', 'Creativity', 'Time Management', 'Collaboration',
    'Negotiation', 'Presentation',
]

OBSOLETE_SKILLS = ['Adobe Flash', 'Silverlight', 'COBOL']

CATEGORISED_SKILLS_TEXT = (
    "Languages: Python, JavaScript\n"
    "Frameworks: React, FastAPI, Node.js\n"
    "Databases: PostgreSQL, Redis\n"
    "Tools: Docker, Git, AWS"
)

EXP_TEXT_WITH_SKILLS = (
    "Developed backend services using Python and FastAPI. "
    "Deployed on AWS using Docker containers. "
    "Built React frontend connecting to PostgreSQL and Redis."
)


def _parsed(
    skills=None,
    raw_text='',
    skills_section='',
    exp_text='',
    proj_text='',
):
    return {
        'skills':   skills or [],
        'raw_text': raw_text,
        'sections': {
            'skills':     skills_section,
            'experience': exp_text,
            'projects':   proj_text,
        },
    }


# ═══════════════════════════════════════════════════════════════════════════════
# A. SK-01 — Skills section presence
# ═══════════════════════════════════════════════════════════════════════════════

class TestSK01Presence:

    def test_five_skills_scores_2(self):
        r = score_skills_section(_parsed(skills=['Python', 'Java', 'React', 'Docker', 'AWS']))
        assert r['sub_scores']['presence'] == 2.0

    def test_ten_skills_scores_2(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL))
        assert r['sub_scores']['presence'] == 2.0

    def test_four_skills_scores_1(self):
        r = score_skills_section(_parsed(skills=['Python', 'React', 'Docker', 'AWS']))
        assert r['sub_scores']['presence'] == 1.0

    def test_three_skills_scores_1(self):
        r = score_skills_section(_parsed(skills=['Python', 'React', 'Docker']))
        assert r['sub_scores']['presence'] == 1.0

    def test_two_skills_scores_0_5(self):
        r = score_skills_section(_parsed(skills=['Python', 'React']))
        assert r['sub_scores']['presence'] == 0.5

    def test_one_skill_scores_0_5(self):
        r = score_skills_section(_parsed(skills=['Python']))
        assert r['sub_scores']['presence'] == 0.5

    def test_no_skills_scores_0(self):
        r = score_skills_section(_parsed(skills=[]))
        assert r['sub_scores']['presence'] == 0.0

    def test_no_skills_early_returns(self):
        r = score_skills_section(_parsed(skills=[]))
        # With no skills, only SK-01 runs; all others are 0
        assert r['sub_scores']['categorised'] == 0.0
        assert r['sub_scores']['cross_ref']   == 0.0

    def test_presence_flag_when_missing(self):
        r = score_skills_section(_parsed(skills=[]))
        assert any('SK-01' in f for f in r['flags'])

    def test_presence_bonus_when_sufficient(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL))
        assert any('Skills section present' in b for b in r['bonuses'])


# ═══════════════════════════════════════════════════════════════════════════════
# B. SK-02 — Skills categorised
# ═══════════════════════════════════════════════════════════════════════════════

class TestSK02Categorised:

    def test_three_categories_scores_2(self):
        r = score_skills_section(_parsed(
            skills=HARD_SKILLS_IDEAL,
            skills_section=CATEGORISED_SKILLS_TEXT,
        ))
        assert r['sub_scores']['categorised'] == 2.0

    def test_two_categories_scores_1(self):
        skills_text = "Languages: Python, Java\nFrameworks: React, Node.js, FastAPI"
        r = score_skills_section(_parsed(
            skills=['Python', 'Java', 'React', 'Node.js', 'FastAPI'],
            skills_section=skills_text,
        ))
        assert r['sub_scores']['categorised'] == 1.0

    def test_one_category_scores_0_5(self):
        skills_text = "Languages: Python, Java, JavaScript, TypeScript, Go"
        r = score_skills_section(_parsed(
            skills=['Python', 'Java', 'JavaScript', 'TypeScript', 'Go'],
            skills_section=skills_text,
        ))
        assert r['sub_scores']['categorised'] == 0.5

    def test_no_categories_scores_0(self):
        r = score_skills_section(_parsed(
            skills=HARD_SKILLS_IDEAL,
            skills_section="Python, JavaScript, React, Docker, AWS, PostgreSQL",
        ))
        assert r['sub_scores']['categorised'] == 0.0

    def test_category_flag_when_uncategorised(self):
        r = score_skills_section(_parsed(
            skills=HARD_SKILLS_IDEAL,
            raw_text="Python JavaScript React Docker AWS",
        ))
        assert any('SK-02' in f for f in r['flags'])


# ═══════════════════════════════════════════════════════════════════════════════
# C. SK-03 — Count in ideal range
# ═══════════════════════════════════════════════════════════════════════════════

class TestSK03CountRange:

    def test_8_skills_scores_1_5(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL[:8]))
        assert r['sub_scores']['count_range'] == 1.5

    def test_15_skills_scores_1_5(self):
        skills = [f'Skill{i}' for i in range(15)]
        # Override hard skill lookup isn't needed — just test the count tier
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['count_range'] == 1.5

    def test_20_skills_scores_1_5(self):
        skills = [f'Skill{i}' for i in range(20)]
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['count_range'] == 1.5

    def test_6_skills_scores_1_0(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL[:6]))
        assert r['sub_scores']['count_range'] == 1.0

    def test_5_skills_scores_1_0(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL[:5]))
        assert r['sub_scores']['count_range'] == 1.0

    def test_25_skills_scores_0_75(self):
        skills = [f'Skill{i}' for i in range(25)]
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['count_range'] == 0.75

    def test_35_skills_scores_0_25(self):
        skills = [f'Skill{i}' for i in range(35)]
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['count_range'] == 0.25

    def test_count_bonus_for_ideal_range(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL))
        assert any('ideal' in b.lower() for b in r['bonuses'])


# ═══════════════════════════════════════════════════════════════════════════════
# D. SK-04 — Hard:soft ratio
# ═══════════════════════════════════════════════════════════════════════════════

class TestSK04HardSoftRatio:

    def test_all_hard_skills_scores_1_5(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL))
        assert r['sub_scores']['hard_ratio'] == 1.5

    def test_majority_hard_scores_1_5(self):
        # 8 hard + 2 soft = 80% hard
        skills = list(HARD_SKILLS_IDEAL[:8]) + ['Communication', 'Leadership']
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['hard_ratio'] == 1.5

    def test_60pct_hard_scores_1_0(self):
        # 6 hard + 4 soft = 60% hard (50–69% tier)
        skills = list(HARD_SKILLS_IDEAL[:6]) + ['Communication', 'Leadership', 'Teamwork', 'Adaptability']
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['hard_ratio'] == 1.0

    def test_50pct_hard_scores_1_0(self):
        skills = list(HARD_SKILLS_IDEAL[:5]) + list(SOFT_SKILLS_HEAVY[:5])
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['hard_ratio'] == 1.0

    def test_40pct_hard_scores_0_5(self):
        # 4 hard + 6 soft = 40% hard
        skills = list(HARD_SKILLS_IDEAL[:4]) + list(SOFT_SKILLS_HEAVY[:6])
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['hard_ratio'] == 0.5

    def test_mostly_soft_scores_0(self):
        r = score_skills_section(_parsed(skills=SOFT_SKILLS_HEAVY))
        assert r['sub_scores']['hard_ratio'] == 0.0

    def test_hard_ratio_flag_when_soft_heavy(self):
        skills = list(HARD_SKILLS_IDEAL[:4]) + list(SOFT_SKILLS_HEAVY[:6])
        r = score_skills_section(_parsed(skills=skills))
        assert any('SK-04' in f for f in r['flags'])


# ═══════════════════════════════════════════════════════════════════════════════
# E. SK-05 — No obsolete technologies
# ═══════════════════════════════════════════════════════════════════════════════

class TestSK05NoObsolete:

    def test_no_obsolete_scores_1_5(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL))
        assert r['sub_scores']['no_obsolete'] == 1.5

    def test_one_obsolete_scores_0_75(self):
        skills = list(HARD_SKILLS_IDEAL) + ['Adobe Flash']
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['no_obsolete'] == 0.75

    def test_two_obsolete_scores_0(self):
        skills = list(HARD_SKILLS_IDEAL) + ['Adobe Flash', 'Silverlight']
        r = score_skills_section(_parsed(skills=skills))
        assert r['sub_scores']['no_obsolete'] == 0.0

    def test_two_obsolete_adds_penalty(self):
        skills = list(HARD_SKILLS_IDEAL) + ['Adobe Flash', 'Silverlight']
        r = score_skills_section(_parsed(skills=skills))
        assert any('SK-05' in p for p in r['penalties'])

    def test_one_obsolete_adds_flag(self):
        skills = list(HARD_SKILLS_IDEAL) + ['Adobe Flash']
        r = score_skills_section(_parsed(skills=skills))
        assert any('SK-05' in f for f in r['flags'])

    def test_no_obsolete_bonus(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL))
        assert any('obsolete' in b.lower() for b in r['bonuses'])


# ═══════════════════════════════════════════════════════════════════════════════
# F. SK-06 — Skills evidenced in experience/projects
# ═══════════════════════════════════════════════════════════════════════════════

class TestSK06CrossReference:

    def test_all_skills_in_exp_scores_1_5(self):
        skills = ['Python', 'FastAPI', 'AWS', 'Docker', 'PostgreSQL',
                  'Redis', 'React', 'Node.js', 'Git', 'JavaScript']
        r = score_skills_section(_parsed(
            skills=skills,
            exp_text=EXP_TEXT_WITH_SKILLS,
        ))
        assert r['sub_scores']['cross_ref'] == 1.5

    def test_60pct_cross_ref_scores_1_5(self):
        # 6 of 10 skills appear in exp_text
        skills = ['Python', 'FastAPI', 'AWS', 'Docker', 'PostgreSQL', 'Redis',
                  'Kubernetes', 'Kafka', 'Spark', 'Hadoop']
        r = score_skills_section(_parsed(
            skills=skills,
            exp_text=EXP_TEXT_WITH_SKILLS,  # contains Python, FastAPI, AWS, Docker, PostgreSQL, Redis
        ))
        assert r['sub_scores']['cross_ref'] == 1.5

    def test_50pct_cross_ref_scores_1_0(self):
        # 5 of 10 → 50% = 40–59% tier
        skills = ['Python', 'FastAPI', 'AWS', 'Docker', 'PostgreSQL',
                  'Kubernetes', 'Kafka', 'Spark', 'Hadoop', 'Airflow']
        r = score_skills_section(_parsed(
            skills=skills,
            exp_text="Developed services using Python and FastAPI. Deployed on AWS using Docker with PostgreSQL.",
        ))
        assert r['sub_scores']['cross_ref'] == 1.0

    def test_25pct_cross_ref_scores_0_5(self):
        # 2 of 8 skills = 25% — falls in 20–39% tier → 0.5
        skills = ['Python', 'FastAPI', 'Kubernetes', 'Kafka', 'Spark',
                  'Hadoop', 'Airflow', 'Scala']
        r = score_skills_section(_parsed(
            skills=skills,
            exp_text="Built a Python service with FastAPI to process data.",  # Python + FastAPI
        ))
        assert r['sub_scores']['cross_ref'] == 0.5

    def test_no_exp_proj_gives_benefit_of_doubt(self):
        r = score_skills_section(_parsed(skills=HARD_SKILLS_IDEAL))
        assert r['sub_scores']['cross_ref'] == 1.5
        assert any('benefit of the doubt' in b.lower() for b in r['bonuses'])

    def test_low_cross_ref_adds_flag(self):
        skills = ['Python', 'Kubernetes', 'Kafka', 'Spark', 'Hadoop',
                  'Airflow', 'Scala', 'Rust']
        r = score_skills_section(_parsed(
            skills=skills,
            exp_text="Built a simple web page using HTML.",
        ))
        assert any('SK-06' in f for f in r['flags'])


# ═══════════════════════════════════════════════════════════════════════════════
# G. Aggregation & metadata
# ═══════════════════════════════════════════════════════════════════════════════

class TestSKAggregation:

    PERFECT_SKILLS = HARD_SKILLS_IDEAL  # 10 hard skills, ideal count
    PERFECT_SKILLS_TEXT = CATEGORISED_SKILLS_TEXT

    def test_max_score_is_10(self):
        r = score_skills_section(_parsed(skills=self.PERFECT_SKILLS))
        assert r['max_score'] == 10
        assert r['max'] == 10

    def test_module_id_is_SK(self):
        r = score_skills_section(_parsed(skills=self.PERFECT_SKILLS))
        assert r['module_id'] == 'SK'

    def test_module_name_is_skills_section(self):
        r = score_skills_section(_parsed(skills=self.PERFECT_SKILLS))
        assert r['module_name'] == 'Skills Section'

    def test_sub_scores_has_all_6_keys(self):
        r = score_skills_section(_parsed(skills=self.PERFECT_SKILLS))
        expected = {'presence', 'categorised', 'count_range', 'hard_ratio', 'no_obsolete', 'cross_ref'}
        assert set(r['sub_scores'].keys()) == expected

    def test_score_never_exceeds_10(self):
        r = score_skills_section(_parsed(
            skills=self.PERFECT_SKILLS,
            skills_section=self.PERFECT_SKILLS_TEXT,
            exp_text=EXP_TEXT_WITH_SKILLS,
        ))
        assert r['score'] <= 10.0

    def test_score_non_negative(self):
        r = score_skills_section(_parsed(skills=[]))
        assert r['score'] >= 0.0

    def test_perfect_resume_scores_high(self):
        r = score_skills_section(_parsed(
            skills=self.PERFECT_SKILLS,
            skills_section=self.PERFECT_SKILLS_TEXT,
            exp_text=EXP_TEXT_WITH_SKILLS,
        ))
        assert r['score'] >= 8.0

    def test_empty_resume_scores_low(self):
        r = score_skills_section(_parsed(skills=[]))
        assert r['score'] == 0.0

    def test_result_has_all_required_keys(self):
        r = score_skills_section(_parsed(skills=self.PERFECT_SKILLS))
        for key in ['module_id', 'module_name', 'score', 'max', 'max_score',
                    'flags', 'bonuses', 'penalties', 'sub_scores']:
            assert key in r

    def test_score_with_obsolete_less_than_without(self):
        clean  = score_skills_section(_parsed(skills=self.PERFECT_SKILLS))
        dirty  = score_skills_section(_parsed(skills=list(self.PERFECT_SKILLS) + ['Adobe Flash', 'Silverlight']))
        assert clean['score'] > dirty['score']

    def test_categorised_scores_more_than_uncategorised(self):
        uncategorised = score_skills_section(_parsed(skills=self.PERFECT_SKILLS))
        categorised   = score_skills_section(_parsed(
            skills=self.PERFECT_SKILLS,
            skills_section=self.PERFECT_SKILLS_TEXT,
        ))
        assert categorised['score'] >= uncategorised['score']

    def test_no_skills_returns_0_and_has_flag(self):
        r = score_skills_section(_parsed(skills=[]))
        assert r['score'] == 0.0
        assert any('SK-01' in f for f in r['flags'])

    def test_maximum_achievable_score_is_10(self):
        assert MAX == 10
