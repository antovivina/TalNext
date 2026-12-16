"""
pipeline.py  (Stage 10)  -  the whole analysis in ONE place, with no web code.

main.py (the API) only talks to this file. This file only reuses the modules built in
earlier stages, so no resume-processing logic is duplicated:

    resume_parser      -> PDF -> raw text                       (Stage 3)
    resume_analyzer    -> sections, skills, education, ...      (Stage 4-5)
    jd_analyzer        -> the five job descriptions             (Stage 6)
    feature_extraction -> TF-IDF vectorizer                     (Stage 7)
    matcher            -> cosine similarity + skill matching    (Stage 8)
    recommendation     -> scoring, ranking, suggestions         (Stage 9)
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from backend.feature_extraction import JobVectorizer
from backend.jd_analyzer import JD_FOLDER, ROLE_FILES, load_all_job_descriptions
from backend.recommendation import recommend
from backend.resume_analyzer import analyze_resume
from backend.resume_parser import ResumeParseError, extract_text_from_pdf

DISCLAIMER = (
    "Match percentages measure how closely the resume's content aligns with each job description, "
    "using TF-IDF cosine similarity and skill matching. They are NOT a probability of being hired. "
    "The method is similarity-based; no supervised or deep-learning model was trained."
)


@dataclass
class AnalysisContext:
    """Everything that is loaded once and reused for every resume."""
    jobs: dict = field(default_factory=dict)          # {role_key: job analysis}
    problems: dict = field(default_factory=dict)      # {role_key: error message}
    vectorizer: JobVectorizer = None                  # fitted on the job descriptions

    @property
    def ready(self):
        """Usable only when ALL five job descriptions loaded and the vectorizer is fitted."""
        return len(self.jobs) == len(ROLE_FILES) and not self.problems and self.vectorizer is not None


def load_context(folder=JD_FOLDER):
    """Load the job descriptions and fit the TF-IDF vectorizer. Never raises: problems are recorded."""
    jobs, problems = load_all_job_descriptions(folder)
    vectorizer = None
    if len(jobs) == len(ROLE_FILES) and not problems:
        try:
            vectorizer = JobVectorizer().fit(jobs)
        except ValueError as error:
            problems["tfidf"] = str(error)
    return AnalysisContext(jobs=jobs, problems=problems, vectorizer=vectorizer)


def _build_warnings(analysis):
    """Honest notes about the quality of what could be extracted from THIS resume."""
    warnings = []
    skill_count = len(analysis["skills"])
    if skill_count == 0:
        warnings.append("No recognised skills were found. The resume may not be technology-focused, or it may "
                        "use skill names that are not in the system's skill vocabulary.")
    elif skill_count < 5:
        warnings.append(f"Only {skill_count} recognised skill(s) were found, so the match results may be unreliable.")
    if not analysis["sections_found"]:
        warnings.append("No standard section headings (Skills, Education, Experience ...) were detected, "
                        "so education, experience and projects could not be extracted.")
    return warnings


def analyze_resume_text(raw_text, context, filename=None):
    """
    Analyse already-extracted resume text and return the complete result dictionary.
    Raises ResumeParseError if the text is empty.
    """
    if raw_text is None or not raw_text.strip():
        raise ResumeParseError("The resume contains no text.")
    if not context.ready:
        raise RuntimeError("Job descriptions are not loaded: " + "; ".join(context.problems.values()))

    analysis = analyze_resume(raw_text)
    result = recommend(analysis, raw_text, context.jobs, context.vectorizer)

    return {
        "filename": filename,
        "candidate": {
            "name": analysis["name"],
            "summary": analysis["summary"],
            "sections_found": analysis["sections_found"],
            "education": analysis["education"],
            "degrees_detected": analysis["degrees_detected"],
            "experience": analysis["experience"],
            "projects": analysis["projects"],
            "certifications": analysis["certifications"],
        },
        "skills": {
            "all": analysis["skills"],
            "technical_by_category": analysis["technical_skills"],
            "soft": analysis["soft_skills"],
        },
        "best_match": result["best_match"],
        "roles": result["roles"],
        "scoring_method": result["scoring_method"],
        "warnings": _build_warnings(analysis),
        "disclaimer": DISCLAIMER,
    }


def analyze_pdf_file(pdf_path, context, filename=None):
    """Extract the text from a PDF file on disk, then analyse it."""
    raw_text = extract_text_from_pdf(pdf_path)          # raises ResumeParseError for bad PDFs
    return analyze_resume_text(raw_text, context, filename or Path(pdf_path).name)
