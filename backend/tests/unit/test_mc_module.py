"""
Unit tests for MC — Personal Details (6 pts)
=========================================================
Tests every sub-rule and scoring tier for MC-01 through MC-06.

Run with:
    cd backend
    pytest tests/unit/test_mc_module.py -v
"""
import pytest
from app.services.brd_modules.mc_module import score_identity_contact


# ── Builder helpers ───────────────────────────────────────────────────────────

def _parsed(
    name="",
    email="",
    phone="",
    linkedin="",
    github="",
    raw_text="",
):
    """Build a minimal parsed-resume dict for the MC module."""
    return {
        "contact_info": {
            "name":     name,
            "email":    email,
            "phone":    phone,
            "linkedin": linkedin,
            "github":   github,
        },
        "raw_text": raw_text,
        "skills":   [],
    }


def _score(result):
    return result["score"]


def _sub(result, key):
    return result["sub_scores"][key]


def _has_flag(result, fragment):
    return any(fragment in f for f in result["flags"] + result["penalties"])


def _has_bonus(result, fragment):
    return any(fragment in b for b in result["bonuses"])


# ═══════════════════════════════════════════════════════════════════════════════
# MC-01  NAME
# ═══════════════════════════════════════════════════════════════════════════════

class TestMC01Name:

    def test_first_last_scores_1(self):
        r = score_identity_contact(_parsed(name="Akshat Mehta"))
        assert _sub(r, "name") == 1.0

    def test_first_middle_last_scores_1_plus_bonus(self):
        r = score_identity_contact(_parsed(name="Akshat Kumar Mehta"))
        assert _sub(r, "name") == 1.0
        assert _has_bonus(r, "Middle name present")

    def test_middle_name_bonus_adds_0_2_to_total(self):
        # name(1.0 + 0.2 bonus) + no_image benefit-of-doubt(1.0) = 2.2
        r = score_identity_contact(_parsed(name="Akshat Kumar Mehta"))
        assert _score(r) == pytest.approx(2.2, abs=0.05)

    def test_single_word_name_scores_0(self):
        r = score_identity_contact(_parsed(name="Akshat"))
        assert _sub(r, "name") == 0.0
        assert _has_flag(r, "MC-01")

    def test_missing_name_scores_0(self):
        r = score_identity_contact(_parsed(name=""))
        assert _sub(r, "name") == 0.0
        assert _has_flag(r, "MC-01")


# ═══════════════════════════════════════════════════════════════════════════════
# MC-02  EMAIL
# ═══════════════════════════════════════════════════════════════════════════════

class TestMC02Email:

    def test_valid_email_scores_1(self):
        r = score_identity_contact(_parsed(email="akshat.mehta@gmail.com"))
        assert _sub(r, "email") == 1.0

    def test_valid_email_with_plus(self):
        r = score_identity_contact(_parsed(email="akshat+work@gmail.com"))
        assert _sub(r, "email") == 1.0

    def test_invalid_format_no_at_scores_0(self):
        r = score_identity_contact(_parsed(email="akshatgmail.com"))
        assert _sub(r, "email") == 0.0
        assert _has_flag(r, "MC-02")

    def test_invalid_format_no_domain_scores_0(self):
        r = score_identity_contact(_parsed(email="akshat@"))
        assert _sub(r, "email") == 0.0

    def test_missing_email_scores_0(self):
        r = score_identity_contact(_parsed(email=""))
        assert _sub(r, "email") == 0.0
        assert _has_flag(r, "MC-02")

    def test_unprofessional_email_still_scores_1_but_penalty(self):
        # hotdude@gmail.com — valid format but unprofessional → 1 pt + penalty notice
        r = score_identity_contact(_parsed(email="hotdude123@gmail.com"))
        assert _sub(r, "email") == 1.0
        assert any("informal" in p for p in r["penalties"])

    def test_email_fallback_from_raw_text(self):
        # contact_info has no email but raw_text contains one
        r = score_identity_contact(_parsed(
            email="",
            raw_text="Contact: akshat@company.io | Phone: 1234567890",
        ))
        assert _sub(r, "email") == 1.0


# ═══════════════════════════════════════════════════════════════════════════════
# MC-03  PHONE
# ═══════════════════════════════════════════════════════════════════════════════

class TestMC03Phone:

    def test_phone_with_country_code_scores_1(self):
        r = score_identity_contact(_parsed(phone="+919876543210"))
        assert _sub(r, "phone") == 1.0

    def test_phone_with_country_code_and_space_scores_1(self):
        r = score_identity_contact(_parsed(phone="+91 9876543210"))
        assert _sub(r, "phone") == 1.0

    def test_phone_with_country_code_and_dash_scores_1(self):
        r = score_identity_contact(_parsed(phone="+1-8005551234"))
        assert _sub(r, "phone") == 1.0

    def test_phone_without_country_code_scores_0_5(self):
        r = score_identity_contact(_parsed(phone="9876543210"))
        assert _sub(r, "phone") == 0.5
        assert _has_flag(r, "MC-03")

    def test_phone_with_letters_scores_0(self):
        r = score_identity_contact(_parsed(phone="1800-CALL-NOW"))
        assert _sub(r, "phone") == 0.0
        assert _has_flag(r, "MC-03")

    def test_phone_too_short_scores_0(self):
        r = score_identity_contact(_parsed(phone="12345"))
        assert _sub(r, "phone") == 0.0

    def test_missing_phone_scores_0(self):
        r = score_identity_contact(_parsed(phone=""))
        assert _sub(r, "phone") == 0.0
        assert _has_flag(r, "MC-03")

    def test_phone_fallback_from_raw_text(self):
        r = score_identity_contact(_parsed(
            phone="",
            raw_text="Akshat Mehta | +919876543210 | akshat@mail.com",
        ))
        assert _sub(r, "phone") == 1.0


# ═══════════════════════════════════════════════════════════════════════════════
# MC-04  LINKEDIN
# ═══════════════════════════════════════════════════════════════════════════════

class TestMC04LinkedIn:

    def test_proper_url_scores_1(self):
        r = score_identity_contact(_parsed(linkedin="https://linkedin.com/in/akshat-mehta"))
        assert _sub(r, "linkedin") == 1.0

    def test_url_without_https_scores_1(self):
        r = score_identity_contact(_parsed(linkedin="linkedin.com/in/akshat"))
        assert _sub(r, "linkedin") == 1.0

    def test_text_only_in_contact_scores_0_5(self):
        # contact_info has "LinkedIn" text (no URL), raw_text has keyword
        r = score_identity_contact(_parsed(
            linkedin="",
            raw_text="LinkedIn: akshat-mehta",
        ))
        assert _sub(r, "linkedin") == 0.5
        assert _has_flag(r, "MC-04")

    def test_missing_linkedin_scores_0(self):
        r = score_identity_contact(_parsed(linkedin=""))
        assert _sub(r, "linkedin") == 0.0
        assert _has_flag(r, "MC-04")

    def test_linkedin_url_detected_from_raw_text(self):
        r = score_identity_contact(_parsed(
            linkedin="",
            raw_text="Profile: linkedin.com/in/akshat-mehta-123",
        ))
        assert _sub(r, "linkedin") == 1.0


# ═══════════════════════════════════════════════════════════════════════════════
# MC-05  GITHUB
# ═══════════════════════════════════════════════════════════════════════════════

class TestMC05GitHub:

    def test_proper_url_scores_1(self):
        r = score_identity_contact(_parsed(github="https://github.com/akshat2107"))
        assert _sub(r, "github") == 1.0

    def test_url_without_https_scores_1(self):
        r = score_identity_contact(_parsed(github="github.com/akshat2107"))
        assert _sub(r, "github") == 1.0

    def test_text_only_in_raw_scores_0_5(self):
        r = score_identity_contact(_parsed(
            github="",
            raw_text="GitHub: akshat2107",
        ))
        assert _sub(r, "github") == 0.5
        assert _has_flag(r, "MC-05")

    def test_missing_github_scores_0(self):
        r = score_identity_contact(_parsed(github=""))
        assert _sub(r, "github") == 0.0
        assert _has_flag(r, "MC-05")

    def test_github_url_detected_from_raw_text(self):
        r = score_identity_contact(_parsed(
            github="",
            raw_text="Code: github.com/akshat2107/projects",
        ))
        assert _sub(r, "github") == 1.0


# ═══════════════════════════════════════════════════════════════════════════════
# MC-06  LOCATION
# ═══════════════════════════════════════════════════════════════════════════════

class TestMC06Location:

    def test_city_and_country_scores_1(self):
        r = score_identity_contact(_parsed(raw_text="Mumbai, India"))
        assert _sub(r, "location") == 1.0

    def test_city_only_scores_0_5(self):
        r = score_identity_contact(_parsed(raw_text="Bangalore"))
        assert _sub(r, "location") == 0.5
        assert _has_flag(r, "MC-06")

    def test_country_only_scores_0_5(self):
        r = score_identity_contact(_parsed(raw_text="India"))
        assert _sub(r, "location") == 0.5

    def test_remote_counts_as_both(self):
        # "Remote" matches both city and country regex
        r = score_identity_contact(_parsed(raw_text="Remote"))
        assert _sub(r, "location") == 1.0

    def test_no_location_scores_0(self):
        r = score_identity_contact(_parsed(raw_text="John Doe | john@example.com"))
        assert _sub(r, "location") == 0.0
        assert _has_flag(r, "MC-06")

    def test_london_uk_scores_1(self):
        r = score_identity_contact(_parsed(raw_text="London, UK"))
        assert _sub(r, "location") == 1.0

    def test_new_york_usa_scores_1(self):
        r = score_identity_contact(_parsed(raw_text="New York, USA"))
        assert _sub(r, "location") == 1.0


# ═══════════════════════════════════════════════════════════════════════════════
# AGGREGATE / INTEGRATION
# ═══════════════════════════════════════════════════════════════════════════════

class TestMCAggregation:

    def test_perfect_resume_scores_6(self):
        # 6 fields (1 each) + no_image benefit-of-doubt (1) = 7; middle name adds 0.2 bonus capped at MAX=7
        r = score_identity_contact(_parsed(
            name="Akshat Kumar Mehta",           # 1.0 + 0.2 bonus
            email="akshat.mehta@gmail.com",      # 1.0
            phone="+919876543210",               # 1.0
            linkedin="linkedin.com/in/akshat",   # 1.0
            github="github.com/akshat2107",      # 1.0
            raw_text="Mumbai, India",            # 1.0
        ))
        assert _score(r) == 7.0

    def test_perfect_first_last_no_middle_scores_6_without_bonus(self):
        # 6 fields (1 each) + no_image benefit-of-doubt (1) = 7
        r = score_identity_contact(_parsed(
            name="Akshat Mehta",
            email="akshat@gmail.com",
            phone="+919876543210",
            linkedin="linkedin.com/in/akshat",
            github="github.com/akshat2107",
            raw_text="Bangalore, India",
        ))
        assert _score(r) == 7.0

    def test_all_missing_scores_1(self):
        # All fields missing → 0, but no_image benefit-of-doubt gives 1.0
        r = score_identity_contact(_parsed())
        assert _score(r) == 1.0
        assert len(r["flags"]) == 6

    def test_partial_resume_correct_total(self):
        # name(1) + email(1) + phone(0.5) + linkedin(0) + github(0) + location(0) + no_image_benefit(1) = 3.5
        r = score_identity_contact(_parsed(
            name="Akshat Mehta",
            email="akshat@gmail.com",
            phone="9876543210",
            raw_text="Some text with no location",
        ))
        assert _score(r) == pytest.approx(3.5, abs=0.05)

    def test_score_never_exceeds_max(self):
        # All perfect + middle name bonus should not exceed MAX=7
        r = score_identity_contact(_parsed(
            name="Akshat Kumar Mehta",
            email="akshat@gmail.com",
            phone="+919876543210",
            linkedin="linkedin.com/in/akshat",
            github="github.com/akshat",
            raw_text="Mumbai, India",
        ))
        assert _score(r) <= 7.0

    def test_module_metadata(self):
        r = score_identity_contact(_parsed())
        assert r["module_id"]   == "MC"
        assert r["max_score"]   == 7
        assert r["max"]         == 7
        assert "sub_scores"     in r
        assert set(r["sub_scores"].keys()) == {"name", "email", "phone", "linkedin", "github", "location", "no_profile_image"}
