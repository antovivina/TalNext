
"""
matcher.py  (Stage 8)  -  the matching engine

Two independent signals are produced here:

  1. TEXT SIMILARITY
       Measures overlap between resume and job description wording
       using TF-IDF and cosine similarity.

  2. SKILL MATCHING
       Compares extracted resume skills with job requirements.
       Alternative skills count as one requirement.
"""

from sklearn.metrics.pairwise import cosine_similarity

from backend.skills_vocabulary import RELATED_EVIDENCE


# ---------------------------------------------------------------------------
# Signal 1: cosine similarity
# ---------------------------------------------------------------------------
def compute_text_similarities(job_vectorizer, resume_vector):
    """
    Cosine similarity between ONE resume vector and every job-description vector.
    Returns {role_key: similarity between 0.0 and 1.0}.
    """
    scores = cosine_similarity(resume_vector, job_vectorizer.job_matrix)[0]

    return {
        role_key: float(max(0.0, min(1.0, score)))
        for role_key, score in zip(job_vectorizer.role_keys, scores)
    }


# ---------------------------------------------------------------------------
# Signal 2: skill matching
# ---------------------------------------------------------------------------
def _check_group(options, resume_skill_set):
    """
    Check one requirement group (a list of alternative skills).
    """
    requirement_text = " or ".join(options)

    # 1) Direct match
    for option in options:
        if option in resume_skill_set:
            return {
                "requirement": requirement_text,
                "options": options,
                "satisfied": True,
                "matched_with": option,
                "match_type": "direct",
                "related_evidence": []
            }

    # 2) Related evidence
    for option in options:
        tools = [
            tool for tool in RELATED_EVIDENCE.get(option, [])
            if tool in resume_skill_set
        ]

        if tools:
            return {
                "requirement": requirement_text,
                "options": options,
                "satisfied": True,
                "matched_with": option,
                "match_type": "related",
                "related_evidence": tools
            }

    return {
        "requirement": requirement_text,
        "options": options,
        "satisfied": False,
        "matched_with": None,
        "match_type": None,
        "related_evidence": []
    }


def match_skills(resume_skills, job):
    """
    Compare resume skills with one job's requirements.
    Returns matched/missing skills and coverage fractions.
    """
    resume_skill_set = set(resume_skills)

    # Required skills
    group_results = [
        _check_group(group, resume_skill_set)
        for group in job["required_skill_groups"]
    ]

    matched_required = [
        result for result in group_results if result["satisfied"]
    ]

    missing_required = [
        result for result in group_results if not result["satisfied"]
    ]

    total_required = len(group_results)

    required_coverage = (
        len(matched_required) / total_required
        if total_required else 0.0
    )

    # Preferred skills
    preferred_results = [
        _check_group([skill], resume_skill_set)
        for skill in job["preferred_skills"]
    ]

    matched_preferred = [
        result for result in preferred_results if result["satisfied"]
    ]

    missing_preferred = [
        result for result in preferred_results if not result["satisfied"]
    ]

    total_preferred = len(preferred_results)

    preferred_coverage = (
        len(matched_preferred) / total_preferred
        if total_preferred else 0.0
    )

    return {
        "matched_required": matched_required,
        "missing_required": missing_required,
        "matched_preferred": matched_preferred,
        "missing_preferred": missing_preferred,
        "required_total": total_required,
        "preferred_total": total_preferred,
        "required_coverage": required_coverage,
        "preferred_coverage": preferred_coverage,
    }
