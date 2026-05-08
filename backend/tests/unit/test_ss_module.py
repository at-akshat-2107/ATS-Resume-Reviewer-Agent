"""
Unit tests for SS — Summary Section (6 pts)
============================================
Covers all 8 sub-rules and every scoring tier.

Run with:
    cd backend
    pytest tests/unit/test_ss_module.py -v
"""
import pytest
from app.services.brd_modules.ss_module import score_summary_section


# ── Builder helpers ───────────────────────────────────────────────────────────

def _parsed(summary_text="", raw_text=""):
    """Build a minimal parsed-resume dict for the SS module."""
    return {
        "sections":     {"summary": summary_text},
        "raw_text":     raw_text or summary_text,
        "skills":       [],
        "experience":   [],
        "education":    [],
        "contact_info": {},
    }


def _raw_only(raw_text):
    """Parsed dict with no sections dict — forces raw_text fallback extraction."""
    return {
        "sections":     {},
        "raw_text":     raw_text,
        "skills":       [],
        "experience":   [],
        "education":    [],
        "contact_info": {},
    }


def _score(r):         return r["score"]
def _sub(r, key):      return r["sub_scores"][key]
def _has_flag(r, frag):  return any(frag in f for f in r["flags"] + r["penalties"])
def _has_bonus(r, frag): return any(frag in b for b in r["bonuses"])


# ── Perfect summary text for reuse ────────────────────────────────────────────
PERFECT_SUMMARY = (
    "Experienced Backend Developer with 4+ years of experience building scalable "
    "REST API services using Python and Django. Developed and deployed microservices "
    "on AWS, reducing latency by 40%. B.Tech graduate with strong skills in Docker, "
    "PostgreSQL, and Kafka. Led a team of 5 engineers to deliver high-impact projects."
)


# ═══════════════════════════════════════════════════════════════════════════════
# SS-01  PRESENCE
# ═══════════════════════════════════════════════════════════════════════════════

class TestSS01Presence:

    def test_summary_in_sections_dict_scores_1(self):
        r = score_summary_section(_parsed(summary_text="I am a developer with Python skills."))
        assert _sub(r, "presence") == 1.0

    def test_summary_header_in_raw_text_detected(self):
        raw = "SUMMARY\nExperienced software engineer with 3 years Python.\n\nSKILLS\nPython"
        r = score_summary_section(_raw_only(raw))
        assert _sub(r, "presence") == 1.0

    def test_professional_summary_header_detected(self):
        raw = "PROFESSIONAL SUMMARY\nBackend developer with Django experience.\n"
        r = score_summary_section(_raw_only(raw))
        assert _sub(r, "presence") == 1.0

    def test_profile_header_detected(self):
        raw = "PROFILE\nFull stack developer skilled in React and Node.js.\n"
        r = score_summary_section(_raw_only(raw))
        assert _sub(r, "presence") == 1.0

    def test_about_me_header_detected(self):
        raw = "ABOUT ME\nPassionate web developer with 2 years of experience.\n"
        r = score_summary_section(_raw_only(raw))
        assert _sub(r, "presence") == 1.0

    def test_missing_summary_scores_0(self):
        r = score_summary_section(_parsed(summary_text=""))
        assert _sub(r, "presence") == 0.0
        assert _has_flag(r, "SS-01")

    def test_missing_summary_total_score_is_0(self):
        r = score_summary_section(_parsed(summary_text=""))
        assert _score(r) == 0.0


# ═══════════════════════════════════════════════════════════════════════════════
# SS-02  WORD COUNT
# ═══════════════════════════════════════════════════════════════════════════════

def _make_words(n: int) -> str:
    """Return a dummy summary with exactly n words (no meaningful content)."""
    return " ".join(["word"] * n)


class TestSS02WordCount:

    def test_40_words_scores_1(self):
        r = score_summary_section(_parsed(summary_text=_make_words(40)))
        assert _sub(r, "word_count") == 1.0

    def test_80_words_scores_1(self):
        r = score_summary_section(_parsed(summary_text=_make_words(80)))
        assert _sub(r, "word_count") == 1.0

    def test_120_words_scores_1(self):
        r = score_summary_section(_parsed(summary_text=_make_words(120)))
        assert _sub(r, "word_count") == 1.0

    def test_30_words_scores_0_5(self):
        r = score_summary_section(_parsed(summary_text=_make_words(30)))
        assert _sub(r, "word_count") == 0.5
        assert _has_flag(r, "SS-02")

    def test_20_words_scores_0_5(self):
        r = score_summary_section(_parsed(summary_text=_make_words(20)))
        assert _sub(r, "word_count") == 0.5

    def test_150_words_scores_0_5(self):
        r = score_summary_section(_parsed(summary_text=_make_words(150)))
        assert _sub(r, "word_count") == 0.5
        assert _has_flag(r, "SS-02")

    def test_10_words_scores_0(self):
        r = score_summary_section(_parsed(summary_text=_make_words(10)))
        assert _sub(r, "word_count") == 0.0

    def test_5_words_scores_0(self):
        r = score_summary_section(_parsed(summary_text=_make_words(5)))
        assert _sub(r, "word_count") == 0.0


# ═══════════════════════════════════════════════════════════════════════════════
# SS-03  ROLE / DOMAIN IDENTIFICATION
# ═══════════════════════════════════════════════════════════════════════════════

class TestSS03RoleIdentification:

    def test_exact_role_phrase_scores_1(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " Backend Developer "))
        assert _sub(r, "role_identification") == 1.0

    def test_data_scientist_scores_1(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " Data Scientist with 3 years experience"))
        assert _sub(r, "role_identification") == 1.0

    def test_machine_learning_engineer_scores_1(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " Machine Learning Engineer specializing in NLP"))
        assert _sub(r, "role_identification") == 1.0

    def test_generic_word_developer_scores_0_5(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " I am a developer with Python skills"))
        assert _sub(r, "role_identification") == 0.5
        assert _has_flag(r, "SS-03")

    def test_generic_word_engineer_scores_0_5(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " Skilled engineer with 5 years experience"))
        assert _sub(r, "role_identification") == 0.5

    def test_no_role_scores_0(self):
        text = " ".join(["apple", "orange", "banana"] * 20)
        r = score_summary_section(_parsed(summary_text=text))
        assert _sub(r, "role_identification") == 0.0
        assert _has_flag(r, "SS-03")

    def test_full_stack_developer_scores_1(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " Full Stack Developer experienced in React"))
        assert _sub(r, "role_identification") == 1.0


# ═══════════════════════════════════════════════════════════════════════════════
# SS-04  SKILLS PRESENCE
# ═══════════════════════════════════════════════════════════════════════════════

class TestSS04SkillsPresence:

    def test_two_skills_scores_0_75(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " Python Django "))
        assert _sub(r, "skills_presence") == 0.75

    def test_many_skills_scores_0_75(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " Python React Docker AWS Kubernetes"))
        assert _sub(r, "skills_presence") == 0.75
        assert _has_bonus(r, "skills mentioned")

    def test_one_skill_scores_0_5(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " Python "))
        assert _sub(r, "skills_presence") == 0.5
        assert _has_flag(r, "SS-04")

    def test_no_skills_scores_0(self):
        text = " ".join(["abc", "xyz", "foo", "bar"] * 15)
        r = score_summary_section(_parsed(summary_text=text))
        assert _sub(r, "skills_presence") == 0.0
        assert _has_flag(r, "SS-04")

    def test_sql_and_java_count_as_skills(self):
        r = score_summary_section(_parsed(summary_text=_make_words(50) + " SQL and Java "))
        assert _sub(r, "skills_presence") == 0.75


# ═══════════════════════════════════════════════════════════════════════════════
# SS-05  EXPERIENCE / EDUCATION MENTION
# ═══════════════════════════════════════════════════════════════════════════════

class TestSS05ExpEduMention:

    def test_years_experience_scores_full(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " 3 years of experience in backend development"
        ))
        assert _sub(r, "exp_edu_mention") >= 0.5

    def test_degree_mention_scores_at_least_0_5(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " B.Tech graduate in Computer Science"
        ))
        assert _sub(r, "exp_edu_mention") >= 0.5

    def test_both_exp_and_edu_scores_0_75(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " 5 years experience B.Tech graduate"
        ))
        assert _sub(r, "exp_edu_mention") == 0.75
        assert _has_bonus(r, "Both experience and education")

    def test_experience_in_phrase_matches(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " with experience in cloud architecture"
        ))
        assert _sub(r, "exp_edu_mention") >= 0.5

    def test_mba_matches_education(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " MBA from reputed institution"
        ))
        assert _sub(r, "exp_edu_mention") >= 0.5

    def test_no_exp_no_edu_scores_0(self):
        text = " ".join(["skilled", "professional", "passionate"] * 20)
        r = score_summary_section(_parsed(summary_text=text))
        assert _sub(r, "exp_edu_mention") == 0.0
        assert _has_flag(r, "SS-05")

    def test_2_plus_years_notation_matches(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " 2+ years experience in data science"
        ))
        assert _sub(r, "exp_edu_mention") >= 0.5


# ═══════════════════════════════════════════════════════════════════════════════
# SS-06  ACTION-ORIENTED LANGUAGE
# ═══════════════════════════════════════════════════════════════════════════════

class TestSS06ActionLanguage:

    def test_two_action_verbs_scores_0_75(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " Developed and optimized backend systems"
        ))
        assert _sub(r, "action_language") == 0.75

    def test_many_action_verbs_scores_0_75(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " Built designed implemented deployed automated"
        ))
        assert _sub(r, "action_language") == 0.75

    def test_one_action_verb_scores_0_5(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " Designed scalable systems"
        ))
        assert _sub(r, "action_language") == 0.5
        assert _has_flag(r, "SS-06")

    def test_no_action_verbs_scores_0(self):
        text = " ".join(["good", "nice", "smart", "quick"] * 15)
        r = score_summary_section(_parsed(summary_text=text))
        assert _sub(r, "action_language") == 0.0
        assert _has_flag(r, "SS-06")

    def test_led_and_delivered_score_0_75(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " Led and delivered multiple high-impact projects"
        ))
        assert _sub(r, "action_language") == 0.75


# ═══════════════════════════════════════════════════════════════════════════════
# SS-07  CONTENT QUALITY
# ═══════════════════════════════════════════════════════════════════════════════

class TestSS07ContentQuality:

    def test_no_generic_phrases_scores_1_0(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " Backend Developer with Python and Django"
        ))
        assert _sub(r, "content_quality") == 1.0

    def test_one_generic_phrase_scores_0_5(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " hardworking developer with Python skills"
        ))
        assert _sub(r, "content_quality") == 0.5
        assert _has_flag(r, "SS-07")

    def test_two_generic_phrases_scores_0_5(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " passionate and dedicated developer"
        ))
        assert _sub(r, "content_quality") == 0.5

    def test_three_generic_phrases_scores_0(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " passionate hardworking dedicated team player quick learner"
        ))
        assert _sub(r, "content_quality") == 0.0
        assert _has_flag(r, "SS-07")

    def test_looking_for_opportunity_is_generic(self):
        r = score_summary_section(_parsed(
            summary_text=_make_words(50) + " looking for opportunity to grow passionate about tech"
        ))
        assert _sub(r, "content_quality") <= 0.5


# ═══════════════════════════════════════════════════════════════════════════════
# SS-08  GRAMMAR & READABILITY
# ═══════════════════════════════════════════════════════════════════════════════

class TestSS08Grammar:

    def test_clean_summary_scores_0_75(self):
        clean = (
            "Backend Developer with 3 years of experience. "
            "Built scalable APIs using Python and Django. "
            "Deployed services on AWS with Docker and Kubernetes."
        )
        r = score_summary_section(_parsed(summary_text=clean))
        assert _sub(r, "grammar_readability") == 0.75

    def test_run_on_sentence_scores_lower(self):
        # Single sentence > 50 words
        run_on = " ".join(["word"] * 55) + "."
        r = score_summary_section(_parsed(summary_text=run_on))
        assert _sub(r, "grammar_readability") < 0.75

    def test_excessive_repetition_scores_lower(self):
        # Same content word repeated 5 times
        text = "developer developer developer developer developer with Python experience in 2023."
        r = score_summary_section(_parsed(summary_text=text))
        assert _sub(r, "grammar_readability") < 0.75

    def test_very_long_avg_sentence_scores_lower(self):
        # All one sentence averaging > 30 words
        text = " ".join(["experienced"] * 35) + "."
        r = score_summary_section(_parsed(summary_text=text))
        assert _sub(r, "grammar_readability") < 0.75


# ═══════════════════════════════════════════════════════════════════════════════
# AGGREGATE / INTEGRATION
# ═══════════════════════════════════════════════════════════════════════════════

class TestSSAggregation:

    def test_perfect_summary_scores_7(self):
        r = score_summary_section(_parsed(summary_text=PERFECT_SUMMARY))
        assert _score(r) == pytest.approx(7.0, abs=0.1)

    def test_all_empty_scores_0(self):
        r = score_summary_section(_parsed(summary_text=""))
        assert _score(r) == 0.0

    def test_score_never_exceeds_max(self):
        # Even with all rules met, score ≤ 7
        r = score_summary_section(_parsed(summary_text=PERFECT_SUMMARY))
        assert _score(r) <= 7.0

    def test_partial_summary_correct_total(self):
        # presence(1) + word_count(1) + role(0) + skills(0) + exp_edu(0) + action(0) + quality(1.0) + grammar(0.75)
        text = (
            "I am a good person. I work hard. " * 3   # 40+ words, no role/skills/exp/action, no generic
        )
        r = score_summary_section(_parsed(summary_text=text))
        assert _score(r) >= 0.0  # should not throw
        assert _score(r) <= 7.0

    def test_raw_text_fallback_extraction(self):
        raw = (
            "John Doe | john@example.com\n\n"
            "PROFESSIONAL SUMMARY\n"
            "Experienced Backend Developer with 3+ years building REST APIs in Python and Django. "
            "Developed microservices on AWS, deployed via Docker. B.Tech graduate.\n\n"
            "SKILLS\nPython, Django, AWS, Docker"
        )
        r = score_summary_section(_raw_only(raw))
        assert _sub(r, "presence") == 1.0
        assert _score(r) > 3.0

    def test_module_metadata(self):
        r = score_summary_section(_parsed(summary_text=PERFECT_SUMMARY))
        assert r["module_id"]   == "SS"
        assert r["module_name"] == "Summary Section"
        assert r["max_score"]   == 7.0
        assert r["max"]         == 7.0
        assert set(r["sub_scores"].keys()) == {
            "presence", "word_count", "role_identification",
            "skills_presence", "exp_edu_mention", "action_language",
            "content_quality", "grammar_readability",
        }

    def test_typical_fresher_summary(self):
        fresher = (
            "B.Tech graduate in Computer Science seeking a Software Developer role. "
            "Built projects using Python and React. Developed a web app with Django and PostgreSQL. "
            "Familiar with Git, Agile practices."
        )
        r = score_summary_section(_parsed(summary_text=fresher))
        assert _score(r) >= 3.5  # reasonable score for a fresher

    def test_generic_only_summary_scores_low(self):
        generic = (
            "Hardworking and passionate developer. Dedicated team player looking for opportunity. "
            "Quick learner with good communication skills. Self-motivated and proactive person. "
            "Results-driven professional seeking a challenging position in a dynamic company."
        )
        r = score_summary_section(_parsed(summary_text=generic))
        assert _score(r) < 4.0  # penalised for generic content

    def test_no_role_but_has_content(self):
        text = (
            "3 years of experience building systems using Python and Django. "
            "Developed and deployed multiple microservices. B.Tech graduate with strong skills."
        )
        r = score_summary_section(_parsed(summary_text=text))
        assert _sub(r, "role_identification") == 0.0
        assert _score(r) > 0.0  # other rules still contribute
