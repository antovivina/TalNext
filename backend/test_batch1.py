"""
test_batch1.py - tests Stages 4, 5 and 6.

Run from the project root:
    python backend/test_batch1.py            -> summary for all 12 resumes + job descriptions
    python backend/test_batch1.py R01        -> full details for one resume (e.g. R01)
"""

import sys
from pathlib import Path

from resume_parser import extract_text_from_pdf, ResumeParseError
import text_preprocessing
from text_preprocessing import preprocess_tokens, preprocess_text, clean_text, load_stop_words
from resume_analyzer import analyze_resume
from jd_analyzer import load_all_job_descriptions

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESUME_FOLDER = PROJECT_ROOT / "dataset" / "resumes"


def test_preprocessing():
    print("=" * 70)
    print("STAGE 4 - Preprocessing check")
    print("=" * 70)
    sample = "Built REST APIs in C++ and C# using .NET & Node.js; CI/CD on AWS, SQL, scikit-learn. Email: a@b.com"
    load_stop_words()
    print("Stop-word source :", text_preprocessing.STOP_WORDS_SOURCE)
    print("Raw text         :", sample)
    print("Cleaned text     :", clean_text(sample))
    tokens = preprocess_tokens(sample)
    print("Final tokens     :", tokens)

    must_survive = ["c++", "c#", ".net", "node.js", "ci/cd", "aws", "sql", "scikit-learn"]
    missing = [t for t in must_survive if t not in tokens]
    print("Technical terms preserved:", "YES" if not missing else f"NO - lost {missing}")
    print()


def test_resumes(only=None):
    print("=" * 70)
    print("STAGE 5 - Resume analysis")
    print("=" * 70)
    files = sorted(RESUME_FOLDER.glob("*.pdf"))
    if only:
        files = [f for f in files if f.stem.upper() == only.upper()]

    for pdf in files:
        try:
            raw = extract_text_from_pdf(pdf)
        except ResumeParseError as error:
            print(f"{pdf.name}: FAILED - {error}")
            continue

        result = analyze_resume(raw)
        print(f"{pdf.name} | name: {result['name']}")
        print(f"   sections : {result['sections_found']}")
        print(f"   skills   : {len(result['skills'])} total "
              f"({len(result['soft_skills'])} soft) | education lines: {len(result['education'])} "
              f"| experience entries: {len(result['experience'])} | projects: {len(result['projects'])} "
              f"| certifications: {len(result['certifications'])}")

        if only:
            print("\n   --- FULL DETAILS ---")
            print("   Summary:", result["summary"])
            for cat, items in result["technical_skills"].items():
                print(f"   {cat}: {', '.join(items)}")
            print("   Soft skills:", ", ".join(result["soft_skills"]) or "none")
            print("   Education:", result["education"])
            print("   Degrees:", result["degrees_detected"])
            for e in result["experience"]:
                print("   EXPERIENCE:", e["title"], f"({len(e['details'])} bullets)")
            for p in result["projects"]:
                print("   PROJECT:", p["title"], f"({len(p['details'])} bullets)")
            print("   Certifications:", result["certifications"])
            print("   Preprocessed text (first 300 chars):", preprocess_text(raw)[:300])
        print()


def test_job_descriptions():
    print("=" * 70)
    print("STAGE 6 - Job description analysis")
    print("=" * 70)
    jobs, problems = load_all_job_descriptions()

    for key, job in jobs.items():
        print(f"[OK] {job['role_name']}  (title in file: {job['title']})")
        print(f"     responsibilities: {len(job['responsibilities'])} | qualifications: {len(job['qualifications'])} "
              f"| experience lines: {len(job['experience_requirements'])}")
        print(f"     required skill groups: {job['required_skill_groups']}")
        print(f"     preferred skills     : {job['preferred_skills']}")
        print()

    for key, message in problems.items():
        print(f"[PROBLEM] {key}: {message}")

    print(f"\nLoaded {len(jobs)} of 5 job descriptions.")


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    test_preprocessing()
    test_resumes(only)
    if not only:
        test_job_descriptions()
