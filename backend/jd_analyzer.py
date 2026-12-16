"""
jd_analyzer.py  (Stage 6)

Reads the five job-description text files and organises each one into:
    title, responsibilities, required skills, qualifications, experience, preferred skills

The job-description text is NEVER rewritten. We only read it and pull information out.

Expected file layout (the same layout your ai_ml_engineer.txt already uses):
    Job Title: ...
    Job Description:
    - responsibility ...
    Required Technical Skills:
    - skill ...
    Required Qualifications:
    - ...
    Required Experience:
    - ...
    Preferred Skills:
    - ...
"""

import re
from pathlib import Path

from backend.skill_extractor import extract_skills

PROJECT_ROOT = Path(__file__).resolve().parent.parent
JD_FOLDER = PROJECT_ROOT / "dataset" / "job_descriptions"

# File name (without .txt)  ->  name shown to the user
ROLE_FILES = {
    "software_developer": "Software Developer",
    "full_stack_developer": "Full Stack Developer",
    "cloud_engineer": "Cloud Engineer",
    "ai_ml_engineer": "AI/ML Engineer",
    "cybersecurity_engineer": "Cybersecurity Engineer",
}


class JobDescriptionError(Exception):
    """Raised when a job description file is missing, empty or unreadable."""


def _classify_heading(heading):
    """Decide which part of the job description a heading belongs to."""
    h = heading.lower()
    if "title" in h:
        return "title"
    if "preferred" in h or "nice to have" in h or "good to have" in h:
        return "preferred"
    if "skill" in h or "technolog" in h or "tools" in h:
        return "required_skills"
    if "qualification" in h or "education" in h:
        return "qualifications"
    if "experience" in h:
        return "experience"
    if "description" in h or "responsibilit" in h or "duties" in h or "role" in h:
        return "responsibilities"
    return None


HEADING_LINE = re.compile(r"^\s*([A-Za-z][A-Za-z /&]{2,60}):\s*(.*)$")


def _split_into_parts(text):
    """Split the file into {part_name: [lines]} using headings that end with ':'."""
    parts = {"title": [], "responsibilities": [], "required_skills": [],
             "qualifications": [], "experience": [], "preferred": []}
    current = None
    for line in text.splitlines():
        if not line.strip():
            continue
        match = HEADING_LINE.match(line)
        if match and not line.lstrip().startswith(("-", "•", "*")):
            part = _classify_heading(match.group(1))
            if part:
                current = part
                inline_value = match.group(2).strip()
                if inline_value:                    # e.g. "Job Title: Cloud Engineer"
                    parts[current].append(inline_value)
                continue
        if current is not None:
            parts[current].append(line.strip().lstrip("-•* ").strip())
    return parts


def _build_skill_groups(lines):
    """
    Turn skill lines into requirement groups. Each group counts as ONE requirement.
      "Python"                -> ["Python"]
      "NumPy and Pandas"      -> ["NumPy"], ["Pandas"]            (both needed)
      "TensorFlow or PyTorch" -> ["TensorFlow", "PyTorch"]        (any ONE is enough)
      "C, C++, or Java"       -> ["C", "C++", "Java"]             (any ONE is enough)
      "IaC basics (e.g., Terraform)"
                              -> ["Infrastructure as Code", "Terraform"]
                                 (Terraform is only an EXAMPLE of the concept, so either is fine)
    """
    groups = []
    for line in lines:
        # Split off examples: text after "e.g." illustrates the requirement, it is not a new one.
        parts = re.split(r"\be\.g\.,?", line, maxsplit=1, flags=re.IGNORECASE)
        main_skills = extract_skills(parts[0])
        example_skills = extract_skills(parts[1]) if len(parts) > 1 else []

        if main_skills and example_skills and len(main_skills) == 1:
            groups.append(main_skills + [s for s in example_skills if s not in main_skills])
            continue

        skills = main_skills if main_skills else example_skills
        if not skills:
            continue
        if re.search(r"\bor\b|/", parts[0], re.IGNORECASE) and len(skills) > 1:
            groups.append(skills)
        else:
            groups.extend([skill] for skill in skills)

    # remove duplicate groups while keeping order
    unique, seen = [], set()
    for group in groups:
        key = tuple(group)
        if key not in seen:
            seen.add(key)
            unique.append(group)
    return unique


def analyze_job_description(text, role_key, role_name):
    """Analyse the text of ONE job description and return an organised dictionary."""
    parts = _split_into_parts(text)

    # Required skills come from the skills section. If a file has no such section,
    # we fall back to the whole text so the role is still usable.
    if parts["required_skills"]:
        required_groups = _build_skill_groups(parts["required_skills"])
    else:
        required_groups = _build_skill_groups(text.splitlines())

    required_flat = sorted({skill for group in required_groups for skill in group})
    preferred_skills = [s for s in extract_skills("\n".join(parts["preferred"])) if s not in required_flat]

    return {
        "role_key": role_key,
        "role_name": role_name,
        "title": " ".join(parts["title"]) or role_name,
        "responsibilities": parts["responsibilities"],
        "required_skill_lines": parts["required_skills"],
        "required_skill_groups": required_groups,
        "required_skills": required_flat,
        "preferred_skills": preferred_skills,
        "preferred_lines": parts["preferred"],
        "certification_hints": [line for line in parts["preferred"] if "certif" in line.lower()],
        "qualifications": parts["qualifications"],
        "experience_requirements": parts["experience"],
        "full_text": text,     # untouched original text (used later for TF-IDF)
    }


def load_job_description(role_key, folder=JD_FOLDER):
    """Load and analyse one job description file. Raises JobDescriptionError on problems."""
    if role_key not in ROLE_FILES:
        raise JobDescriptionError(f"Unknown role: {role_key}")

    path = Path(folder) / f"{role_key}.txt"
    if not path.exists():
        raise JobDescriptionError(f"Missing file: {path.name}")

    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = path.read_text(encoding="cp1252")
        except Exception as error:
            raise JobDescriptionError(f"{path.name} could not be read: {error}")
    except OSError as error:
        raise JobDescriptionError(f"{path.name} could not be read: {error}")

    if not text.strip():
        raise JobDescriptionError(f"{path.name} is empty. Add the job description text and save the file.")

    return analyze_job_description(text, role_key, ROLE_FILES[role_key])


def load_all_job_descriptions(folder=JD_FOLDER):
    """
    Load all five roles. One bad file does not stop the others.
    Returns (jobs, problems):  jobs = {role_key: analysis}, problems = {role_key: message}
    """
    jobs, problems = {}, {}
    for role_key in ROLE_FILES:
        try:
            jobs[role_key] = load_job_description(role_key, folder)
        except JobDescriptionError as error:
            problems[role_key] = str(error)
    return jobs, problems
