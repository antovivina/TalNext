"""
skill_extractor.py  (Stage 5)

Finds skills in any piece of text (a whole resume, one resume section, or one
job-description line) by matching it against the vocabulary in skills_vocabulary.py.

How it works (simple dictionary / pattern matching - NOT a trained model):
    1. For every skill we build one regular expression from its name + aliases.
    2. We search the text with it. Boundaries stop "Java" from matching inside "JavaScript".
    3. Matched skills are reported using their canonical name.
"""

import re

from backend.skills_vocabulary import (
    SKILLS,
    SOFT_SKILLS_CATEGORY,
    CASE_SENSITIVE_SKILLS,
    CASE_SENSITIVE_ALIASES,
    NO_CANONICAL_MATCH,
    OVERLAP_RULES,
)

# A skill must not touch these characters, otherwise "java" would match inside "javascript"
# and "c" would match inside "c++".
_BEFORE = r"(?<![A-Za-z0-9+#])"
_AFTER = r"(?![A-Za-z0-9+#])"


def _alias_to_pattern(alias):
    """Turn an alias like 'problem solving' into a regex that also accepts 'problem-solving'."""
    parts = re.split(r"[\s\-]+", alias.strip())
    return r"[\s\-]+".join(re.escape(part) for part in parts)


def _build_patterns():
    """Compile one regex per skill (done once when the module loads)."""
    patterns = {}
    for name, (category, aliases) in SKILLS.items():
        all_aliases = list(aliases)
        if name not in NO_CANONICAL_MATCH:
            all_aliases.append(name)
        # Longest aliases first so "react native" is tried before "react"
        all_aliases = sorted(set(a.lower() for a in all_aliases), key=len, reverse=True)
        body = "|".join(_alias_to_pattern(a) for a in all_aliases)
        patterns[name] = re.compile(_BEFORE + "(?:" + body + ")" + _AFTER, re.IGNORECASE)
    return patterns


_PATTERNS = _build_patterns()

# Exact-case patterns: single-letter skills (such as C) and capitalised acronyms (such as REST).
# They must stand alone: not touching letters, digits, + # or . on either side.
_CASE_SENSITIVE_PATTERNS = [
    (name, re.compile(r"(?<![A-Za-z0-9+#.])" + re.escape(name) + r"(?![A-Za-z0-9+#.\-])"))
    for name in CASE_SENSITIVE_SKILLS
]
for _skill, _aliases in CASE_SENSITIVE_ALIASES.items():
    for _alias in _aliases:
        _CASE_SENSITIVE_PATTERNS.append(
            (_skill, re.compile(r"(?<![A-Za-z0-9+#.])" + re.escape(_alias) + r"(?![A-Za-z0-9+#])")))


def get_category(skill_name):
    """Return the category of a skill, e.g. 'Cloud & DevOps'."""
    if skill_name in SKILLS:
        return SKILLS[skill_name][0]
    return CASE_SENSITIVE_SKILLS.get(skill_name, "Other")


def _find_all_matches(flat_text):
    """Return a list of (skill_name, start, end) for every match in the text."""
    matches = []
    for name, pattern in _PATTERNS.items():
        for m in pattern.finditer(flat_text):
            matches.append((name, m.start(), m.end()))
    for name, pattern in _CASE_SENSITIVE_PATTERNS:
        for m in pattern.finditer(flat_text):
            matches.append((name, m.start(), m.end()))
    return matches


def _is_swallowed(match, all_matches):
    """True if this match sits inside a longer match of a skill listed in OVERLAP_RULES."""
    name, start, end = match
    blockers = OVERLAP_RULES.get(name, [])
    for other_name, other_start, other_end in all_matches:
        if other_name in blockers and other_start <= start and end <= other_end:
            if (other_end - other_start) > (end - start):
                return True
    return False


def extract_skills(text):
    """
    Return a sorted list of canonical skill names found in the text.
    Example: "Built APIs with FastAPI, JS and Postgres" -> ["FastAPI", "JavaScript", "PostgreSQL"]
    """
    if not text:
        return []

    flat_text = re.sub(r"\s+", " ", text)   # line breaks inside phrases should not break matching
    all_matches = _find_all_matches(flat_text)

    found = set()
    for match in all_matches:
        if not _is_swallowed(match, all_matches):
            found.add(match[0])
    return sorted(found)


def split_technical_and_soft(skills):
    """Split a list of skill names into (technical_by_category, soft_skills_list)."""
    technical = {}
    soft = []
    for skill in skills:
        category = get_category(skill)
        if category == SOFT_SKILLS_CATEGORY:
            soft.append(skill)
        else:
            technical.setdefault(category, []).append(skill)
    return technical, soft
