"""
resume_analyzer.py  (Stage 5)

Understands the structure of a resume:
    - finds the candidate's name
    - splits the text into sections (Skills, Education, Experience, ...)
    - extracts skills, education, experience, projects and certifications

It does NOT depend on one fixed template: headings are recognised by keywords
(e.g. "Work Experience", "EXPERIENCE" and "Internships" all become "experience"),
and a missing section simply produces an empty result.
"""

import re

from backend.skill_extractor import extract_skills, split_technical_and_soft

# ---------------------------------------------------------------------------
# 1. Section headings
# ---------------------------------------------------------------------------
# Order matters: the first match wins (except the education + certifications rule below).
SECTION_PATTERNS = [
    ("projects", r"\bprojects?\b"),
    ("certifications", r"\bcertifications?\b|\bcertificates?\b|\blicen[sc]es?\b|\bcourses?\b"),
    ("education", r"\beducation\b|\bacademics?\b|\bqualifications?\b"),
    ("experience", r"\bexperience\b|\bemployment\b|\bwork history\b|\binternships?\b"),
    ("skills", r"\bskills?\b|\bcompetenc\w*|\btechnologies\b|\btech stack\b"),
    ("summary", r"\bsummary\b|\bprofile\b|\bobjective\b|\babout me\b"),
    ("other", r"\bachievements?\b|\bawards?\b|\bpublications?\b|\binterests?\b|\blanguages?\b"
              r"|\breferences?\b|\bvolunteer\w*|\bextracurricular\w*|\bhobbies\b|\bactivities\b|\bleadership\b"),
]

BULLET_CHARS = "•▪●◦·►■-*–"
CERT_LINE_PATTERN = re.compile(r"certif|nanodegree|coursera|udemy|nptel|licen[sc]e", re.IGNORECASE)
DEGREE_PATTERN = re.compile(
    r"\b(b\.?\s?e\.?|b\.?\s?tech|b\.?\s?sc|b\.?\s?a\.?|b\.?\s?c\.?\s?a|m\.?\s?e\.?|m\.?\s?tech|m\.?\s?sc|m\.?\s?c\.?\s?a|"
    r"mba|ph\.?\s?d|bachelor\w*|master\w*|associate\w*|diploma|doctorate)\b",
    re.IGNORECASE,
)


def classify_heading(line):
    """
    If the line looks like a section heading, return its section name; otherwise None.
    A heading is a SHORT line, with no sentence punctuation, that contains a section keyword.
    """
    text = line.strip().rstrip(":").strip()
    if not text or len(text) > 45:
        return None
    if text[0] in BULLET_CHARS or ":" in text or "," in text or "|" in text:
        return None
    if len(text.split()) > 6 or re.search(r"\d", text):
        return None

    lowered = text.lower()
    matches = [name for name, pattern in SECTION_PATTERNS if re.search(pattern, lowered)]
    if not matches:
        return None
    if "education" in matches and "certifications" in matches:
        return "education"          # "Education & Certifications": cert lines are pulled out later
    return matches[0]


def find_sections(raw_text):
    """Split the resume into {section_name: [lines]} using the headings found."""
    sections = {}
    current = None
    for line in raw_text.splitlines():
        heading = classify_heading(line)
        if heading:
            current = heading
            sections.setdefault(current, [])
        elif current is not None:
            sections[current].append(line)
    return sections


# ---------------------------------------------------------------------------
# 2. Small helpers
# ---------------------------------------------------------------------------
def _tidy(line):
    """Collapse big gaps (from PDF columns) into ' | '."""
    return re.sub(r"\s{2,}", " | ", line.strip())


def _non_empty_lines(lines):
    return [_tidy(line) for line in lines if line.strip()]


def extract_name(raw_text):
    """The name is usually one of the first lines: 2-4 words, letters only."""
    for line in raw_text.splitlines()[:5]:
        text = line.strip()
        if not text or "@" in text or re.search(r"\d", text):
            continue
        words = text.split()
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z.'\-]+", w) for w in words):
            if classify_heading(text) is None:
                return text
    return None


def group_entries(lines):
    """
    Group experience/project lines into entries:
        {"title": "Role | Company | Dates", "details": ["bullet 1", "bullet 2"]}
    A new entry starts at a non-bullet line that comes after a blank line.
    A non-bullet line right after a bullet is just the wrapped end of that bullet.
    """
    entries = []
    current = None
    previous_blank = True
    last_kind = None   # "header" or "detail"

    for raw in lines:
        line = raw.strip()
        if not line:
            previous_blank = True
            continue

        is_bullet = line[0] in BULLET_CHARS
        if is_bullet:
            if current is None:
                current = {"title": "", "details": []}
                entries.append(current)
            current["details"].append(line.lstrip(BULLET_CHARS).strip())
            last_kind = "detail"
        else:
            if current is None or previous_blank:
                current = {"title": _tidy(line), "details": []}
                entries.append(current)
                last_kind = "header"
            elif last_kind == "header":
                current["title"] += " | " + _tidy(line)
            else:  # wrapped continuation of the previous bullet
                current["details"][-1] += " " + line
        previous_blank = False

    return entries


# ---------------------------------------------------------------------------
# 3. Main function
# ---------------------------------------------------------------------------
def analyze_resume(raw_text):
    """
    Analyse the RAW resume text and return a dictionary with everything we found.
    Missing sections give empty lists instead of errors.
    """
    sections = find_sections(raw_text)

    # Education section may also contain certifications ("Education & Certifications")
    education_lines = _non_empty_lines(sections.get("education", []))
    certification_lines = _non_empty_lines(sections.get("certifications", []))
    moved = [line for line in education_lines if CERT_LINE_PATTERN.search(line)]
    education_lines = [line for line in education_lines if line not in moved]
    certification_lines += moved

    # If no certification heading exists at all, look for certificate lines anywhere
    if not certification_lines:
        for line in raw_text.splitlines():
            if CERT_LINE_PATTERN.search(line) and classify_heading(line) is None and len(line.strip()) < 120:
                certification_lines.append(_tidy(line))

    # Skills: search the WHOLE resume (tools are also mentioned in projects/experience)
    all_skills = extract_skills(raw_text)
    technical_by_category, soft_skills = split_technical_and_soft(all_skills)
    skills_section_skills = extract_skills("\n".join(sections.get("skills", [])))

    degrees = sorted({m.group(0).strip() for m in DEGREE_PATTERN.finditer("\n".join(education_lines))})

    return {
        "name": extract_name(raw_text),
        "sections_found": sorted(name for name, lines in sections.items() if any(l.strip() for l in lines)),
        "summary": " ".join(l.strip() for l in sections.get("summary", []) if l.strip()),
        "skills": all_skills,
        "technical_skills": technical_by_category,
        "soft_skills": soft_skills,
        "skills_listed_in_skills_section": skills_section_skills,
        "education": education_lines,
        "degrees_detected": degrees,
        "experience": group_entries(sections.get("experience", [])),
        "projects": group_entries(sections.get("projects", [])),
        "certifications": certification_lines,
    }
