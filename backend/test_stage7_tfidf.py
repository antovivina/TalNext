"""
test_stage7_tfidf.py - tests Stage 7 (TF-IDF feature extraction).
Run from the project root:   python backend/test_stage7_tfidf.py
"""

import sys
from pathlib import Path

import numpy as np

from resume_parser import extract_text_from_pdf
from jd_analyzer import load_all_job_descriptions
from feature_extraction import JobVectorizer

PROJECT_ROOT = Path(__file__).resolve().parent.parent
failures = []


def check(description, condition):
    print(("[PASS] " if condition else "[FAIL] ") + description)
    if not condition:
        failures.append(description)


jobs, problems = load_all_job_descriptions()
check("all 5 job descriptions load", len(jobs) == 5 and not problems)

jv = JobVectorizer().fit(jobs)
vocabulary = jv.vectorizer.vocabulary_
print(f"       vocabulary size = {len(vocabulary)} terms, job matrix shape = {jv.job_matrix.shape}")

check("job matrix has 5 rows (one per role)", jv.job_matrix.shape[0] == 5)
check("each job vector is length-normalised (norm = 1)",
      np.allclose(np.sqrt(jv.job_matrix.multiply(jv.job_matrix).sum(axis=1)).A1, 1.0))

for term in ["c++", "ci/cd", "node.js", "scikit-learn", "express.js", "next.js"]:
    check(f"technical term kept in vocabulary: {term}", term in vocabulary)

resume_text = extract_text_from_pdf(PROJECT_ROOT / "dataset" / "resumes" / "R06.pdf")
vec = jv.transform_resume(resume_text)
check("resume vector uses the same vocabulary size as the jobs", vec.shape[1] == jv.job_matrix.shape[1])
check("resume vector is non-empty for a real resume", vec.nnz > 0)
check("same resume gives an identical vector twice (deterministic)",
      np.array_equal(vec.toarray(), jv.transform_resume(resume_text).toarray()))

for label, text in [("empty string", ""), ("only spaces", "   \n  "), ("None", None), ("only numbers/symbols", "123 456 !!!")]:
    v = jv.transform_resume(text)
    check(f"{label} -> safe all-zero vector", v.shape[1] == jv.job_matrix.shape[1] and v.nnz == 0)

try:
    JobVectorizer().transform_resume("python")
    check("transform before fit raises an error", False)
except RuntimeError:
    check("transform before fit raises an error", True)

try:
    JobVectorizer().fit({})
    check("fitting with no job descriptions raises an error", False)
except ValueError:
    check("fitting with no job descriptions raises an error", True)

print("\nTop terms that link R06 to the Cloud Engineer job:", jv.top_shared_terms(vec, "cloud_engineer"))
print("\n" + ("ALL STAGE 7 TESTS PASSED" if not failures else f"{len(failures)} TEST(S) FAILED"))
sys.exit(1 if failures else 0)
