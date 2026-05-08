"""
MC — Personal Details  (7 pts)
==========================================
MC-01  Name validation
         First + Last present          : 1.0 (mandatory)
         Middle name present           : +0.2 bonus (capped at MAX)
         Single word only              : 0
         Missing                       : 0

MC-02  Email validation
         Valid format regex match      : 1.0
         Invalid format                : 0
         Missing                       : 0

MC-03  Phone validation
         Country code + valid digits   : 1.0
         No country code, ≥8 digits    : 0.5
         Contains letters / malformed  : 0
         Missing                       : 0

MC-04  LinkedIn validation
         Proper URL (linkedin.com/in/) : 1.0
         Text mention only             : 0.5
         Missing                       : 0

MC-05  GitHub validation
         Proper URL (github.com/…)     : 1.0
         Text mention only             : 0.5
         Missing                       : 0

MC-06  Location validation
         City + Country both present   : 1.0
         Only one of the two present   : 0.5
         Missing                       : 0

MC-07  No profile image (ATS safety)   : 1.0
         No image detected on page 1   : 1.0
         Profile image detected        : 0
         Source not scannable          : 1.0 (no penalty when undetermined)
"""

import re
from typing import Dict, List
from .shared import is_unprofessional_email
from .image_scanner import scan_for_profile_image_from_parsed

MAX = 7

# ── Regex helpers ─────────────────────────────────────────────────────────────
_EMAIL_RE   = re.compile(r'^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$')
_PHONE_CC   = re.compile(r'^\+\d{1,3}[\s\-]?\d{6,}')   # starts with country code

_LINKEDIN_URL  = re.compile(r'linkedin\.com/in/\S+', re.IGNORECASE)
_LINKEDIN_TEXT = re.compile(r'\blinkedin\b', re.IGNORECASE)

_GITHUB_URL  = re.compile(r'github\.com/\S+', re.IGNORECASE)
_GITHUB_TEXT = re.compile(r'\bgithub\b', re.IGNORECASE)

# City / Country patterns (shared-lite, no import needed here)
_COUNTRY_RE = re.compile(
    r'\b(india|usa|united states|uk|united kingdom|canada|australia|germany|'
    r'france|singapore|uae|remote)\b', re.IGNORECASE,
)
_CITY_RE = re.compile(
    r'\b(mumbai|delhi|bangalore|bengaluru|hyderabad|pune|chennai|kolkata|'
    r'ahmedabad|surat|jaipur|new york|san francisco|london|toronto|sydney|'
    r'berlin|paris|dubai|remote)\b', re.IGNORECASE,
)


def _has_city(text: str) -> bool:
    return bool(_CITY_RE.search(text))


def _has_country(text: str) -> bool:
    return bool(_COUNTRY_RE.search(text))


# ── Scorer ────────────────────────────────────────────────────────────────────

def score_identity_contact(parsed: Dict) -> Dict:
    contact  = parsed.get('contact_info', {})
    raw_text = parsed.get('raw_text', '')

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    sub = {
        'name':             0.0,
        'email':            0.0,
        'phone':            0.0,
        'linkedin':         0.0,
        'github':           0.0,
        'location':         0.0,
        'no_profile_image': 0.0,
    }

    # ── MC-01: Name (1 pt + 0.2 bonus) ───────────────────────────────────────
    name  = (contact.get('name') or '').strip()
    parts = name.split() if name else []

    if len(parts) >= 2:
        score += 1.0
        sub['name'] = 1.0
        bonuses.append(f"Full name present: {name}")
        if len(parts) >= 3:
            score = min(score + 0.2, MAX)
            bonuses.append("Middle name present — +0.2 bonus")
    else:
        flags.append(
            "MC-01: First name + Last name required — single-word or missing name scores 0"
        )

    # ── MC-02: Email (1 pt) ───────────────────────────────────────────────────
    email = (contact.get('email') or '').strip()
    if not email:
        # fallback: search raw_text
        m = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', raw_text)
        if m:
            email = m.group(0)

    if email and _EMAIL_RE.match(email):
        score      += 1.0
        sub['email'] = 1.0
        bonuses.append(f"Valid email: {email}")
        if is_unprofessional_email(email):
            penalties.append(
                f"MC-02: Email '{email}' appears informal — use firstname.lastname@domain.com"
            )
    elif email:
        flags.append(f"MC-02: Email '{email}' has invalid format — check for missing @ or domain")
    else:
        flags.append("MC-02: Email address not found — add a professional email")

    # ── MC-03: Phone (1 pt / 0.5 pt) ─────────────────────────────────────────
    phone = (contact.get('phone') or '').strip()
    if not phone:
        m = re.search(r'[\+]?[\d][\d\s\-().]{7,}', raw_text)
        if m:
            phone = m.group(0).strip()

    if phone:
        digits = re.sub(r'\D', '', phone)
        has_letters = bool(re.search(r'[a-zA-Z]', phone))
        if has_letters or len(digits) < 7:
            flags.append(
                f"MC-03: Phone '{phone}' appears malformed — use digits only, e.g. +91XXXXXXXXXX"
            )
        elif _PHONE_CC.match(phone.strip()):
            score       += 1.0
            sub['phone'] = 1.0
            bonuses.append(f"Phone with country code: {phone}")
        else:
            score       += 0.5
            sub['phone'] = 0.5
            flags.append(
                f"MC-03: Phone present but no country code — "
                "add country code (e.g. +91) for international ATS compatibility"
            )
    else:
        flags.append("MC-03: Phone number not found — add your phone number")

    # ── MC-04: LinkedIn (1 pt / 0.5 pt) ──────────────────────────────────────
    linkedin = (contact.get('linkedin') or '').strip()
    if not linkedin:
        m = _LINKEDIN_URL.search(raw_text)
        if m:
            linkedin = m.group(0)

    if linkedin and _LINKEDIN_URL.search(linkedin):
        score          += 1.0
        sub['linkedin'] = 1.0
        bonuses.append(f"LinkedIn URL present: {linkedin}")
    elif linkedin or _LINKEDIN_TEXT.search(raw_text):
        score          += 0.5
        sub['linkedin'] = 0.5
        flags.append(
            "MC-04: 'LinkedIn' mentioned but no proper URL — "
            "add full URL: https://linkedin.com/in/yourname"
        )
    else:
        flags.append("MC-04: LinkedIn profile missing — add your LinkedIn URL")

    # ── MC-05: GitHub (1 pt / 0.5 pt) ────────────────────────────────────────
    github = (contact.get('github') or '').strip()
    if not github:
        m = _GITHUB_URL.search(raw_text)
        if m:
            github = m.group(0)

    if github and _GITHUB_URL.search(github):
        score         += 1.0
        sub['github']  = 1.0
        bonuses.append(f"GitHub URL present: {github}")
    elif github or _GITHUB_TEXT.search(raw_text):
        score         += 0.5
        sub['github']  = 0.5
        flags.append(
            "MC-05: 'GitHub' mentioned but no proper URL — "
            "add full URL: https://github.com/yourusername"
        )
    else:
        flags.append("MC-05: GitHub profile missing — add your GitHub URL")

    # ── MC-06: Location (1 pt / 0.5 pt) ──────────────────────────────────────
    city    = _has_city(raw_text)
    country = _has_country(raw_text)

    if city and country:
        score           += 1.0
        sub['location']  = 1.0
        bonuses.append("Location: city + country both detected")
    elif city or country:
        score           += 0.5
        sub['location']  = 0.5
        missing = "country" if city else "city"
        flags.append(
            f"MC-06: Partial location detected — add both city and country "
            f"(missing: {missing})"
        )
    else:
        flags.append(
            "MC-06: Location not found — add city and country, or 'Remote'"
        )

    # ── MC-07: No profile image — ATS safety (1 pt) ──────────────────────────
    has_image = scan_for_profile_image_from_parsed(parsed)

    if has_image is True:
        # Image found → 0 pts + penalty flag
        penalties.append(
            "MC-07: Profile photo detected on page 1 — remove it; "
            "ATS systems cannot parse image pixels and photos may introduce "
            "screening bias"
        )
    elif has_image is False:
        # Explicitly confirmed no image → full point
        score                    += 1.0
        sub['no_profile_image']   = 1.0
        bonuses.append("No profile image detected — ATS-safe resume")
    else:
        # Source not available / not a PDF — benefit of the doubt
        score                    += 1.0
        sub['no_profile_image']   = 1.0
        bonuses.append("Profile image check not applicable — no PDF source provided")

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'MC',
        'module_name': 'Personal Details',
        'category':    'MC',
        'label':       'Personal Details',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'name':             sub['name'],
            'email':            sub['email'],
            'phone':            sub['phone'],
            'linkedin':         sub['linkedin'],
            'github':           sub['github'],
            'location':         sub['location'],
            'no_profile_image': sub['no_profile_image'],
        },
    }
