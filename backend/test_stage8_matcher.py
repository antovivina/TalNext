"""
test_stage8_matcher.py - tests Stage 8 (cosine similarity + skill matching).
Run from the project root:   python backend/test_stage8_matcher.py
"""

import sys
from pathlib import Path

from resume_parser import extract_text_from_pdf
from resume_analyzer import analyze_resume
from jd_analyzer import load_all_job_descriptions
from feature_extraction import JobVectorizer
from matcher import compute_text_similarities, match_skills

PROJECT_ROOT = Path(__file__).resolve().parent.parent
failures = []


def check(description, condition):
    print(("[PASS] " if condition else "[FAIL] ") + description)
    if not condition:
        failures.append(description)


def fake_job(groups, preferred=()):
    return {"required_skill_groups": groups, "preferred_skills": list(preferred)}


print("--- A. Skill matching rules (small hand-made examples) ---")

# The example from the docstring of matcher.py
m = match_skills(["Python", "React", "Git"], fake_job([["Python"], ["React", "Next.js"], ["Docker"]]))
check("example: 2 of 3 requirements met -> coverage 66.7%", abs(m["required_coverage"] - 2 / 3) < 1e-9)
check("example: only Docker is missing", [r["requirement"] for r in m["missing_required"]] == ["Docker"])
check("example: 'React or Next.js' satisfied by React", m["matched_required"][1]["matched_with"] == "React")

m = match_skills(["React", "Next.js"], fake_job([["React", "Next.js"]]))
check("both alternatives present -> still ONE requirement (not double counted)",
      m["required_total"] == 1 and len(m["matched_required"]) == 1 and m["required_coverage"] == 1.0)

check("C, C++ or Java: resume with only C satisfies it",
      match_skills(["C"], fake_job([["C", "C++", "Java"]]))["required_coverage"] == 1.0)
check("AWS, Azure or GCP: resume with only Azure satisfies it",
      match_skills(["Azure"], fake_job([["AWS", "Azure", "Google Cloud Platform"]]))["required_coverage"] == 1.0)
check("TensorFlow or PyTorch: resume with only PyTorch satisfies it",
      match_skills(["PyTorch"], fake_job([["TensorFlow", "PyTorch"]]))["required_coverage"] == 1.0)
check("none of the alternatives present -> missing",
      match_skills(["Java"], fake_job([["TensorFlow", "PyTorch"]]))["required_coverage"] == 0.0)

m = match_skills(["PyTorch"], fake_job([["Deep Learning"]]))
check("related evidence: PyTorch counts for Deep Learning, labelled 'related'",
      m["required_coverage"] == 1.0 and m["matched_required"][0]["match_type"] == "related"
      and m["matched_required"][0]["related_evidence"] == ["PyTorch"])
check("direct match is labelled 'direct'",
      match_skills(["Deep Learning"], fake_job([["Deep Learning"]]))["matched_required"][0]["match_type"] == "direct")

m = match_skills(["Python", "Python", "Git", "Git"], fake_job([["Python"], ["Git"]]))
check("duplicate skills in the resume do not double count", m["required_coverage"] == 1.0 and len(m["matched_required"]) == 2)

m = match_skills([], fake_job([["Python"], ["Git"]], preferred=["Agile"]))
check("empty resume skills -> 0% required and 0% preferred", m["required_coverage"] == 0.0 and m["preferred_coverage"] == 0.0)

m = match_skills(["Python"], fake_job([], preferred=[]))
check("job with no requirements does not crash (coverage 0)", m["required_coverage"] == 0.0 and m["preferred_coverage"] == 0.0)

m = match_skills(["Agile", "Teamwork"], fake_job([["Python"]], preferred=["Agile", "Teamwork", "Research", "Debugging"]))
check("preferred coverage = 2 of 4 = 50%", m["preferred_coverage"] == 0.5
      and [p["requirement"] for p in m["matched_preferred"]] == ["Agile", "Teamwork"])

print("\n--- B. Cosine similarity on the real data ---")
jobs, problems = load_all_job_descriptions()
jv = JobVectorizer().fit(jobs)

all_in_range = True
for pdf in sorted((PROJECT_ROOT / "dataset" / "resumes").glob("R*.pdf")):
    sims = compute_text_similarities(jv, jv.transform_resume(extract_text_from_pdf(pdf)))
    if set(sims) != set(jobs) or not all(0.0 <= v <= 1.0 for v in sims.values()):
        all_in_range = False
check("all 12 resumes: similarity for all 5 roles, each between 0 and 1", all_in_range)

for key, job in jobs.items():
    sims = compute_text_similarities(jv, jv.transform_resume(job["full_text"]))
    check(f"a job description's own text is most similar to its own role: {job['role_name']}",
          max(sims, key=sims.get) == key)

zero = compute_text_similarities(jv, jv.transform_resume(""))
check("empty resume text -> similarity 0 for every role", all(v == 0.0 for v in zero.values()))

print("\n--- C. Real resume spot checks (verified by reading the PDFs) ---")
raw = extract_text_from_pdf(PROJECT_ROOT / "dataset" / "resumes" / "R01.pdf")
r01 = analyze_resume(raw)
fs = match_skills(r01["skills"], jobs["full_stack_developer"])
check("R01 vs Full Stack: the only missing requirement is Express.js",
      [x["requirement"] for x in fs["missing_required"]] == ["Express.js"])
check("R01 vs Full Stack: React/Next.js requirement matched with React",
      any(x["requirement"] == "Next.js or React" and x["matched_with"] == "React" for x in fs["matched_required"]))
check("R01 vs Full Stack: 'Deployment & Hosting' met through related evidence (Docker / Google Cloud)",
      any(x["requirement"] == "Deployment & Hosting" and x["match_type"] == "related" for x in fs["matched_required"]))

cy = match_skills(r01["skills"], jobs["cybersecurity_engineer"])
check("R01 vs Cybersecurity: very low coverage (only the 'C, C++ or Python' group)",
      [x["requirement"] for x in cy["matched_required"]] == ["C or C++ or Python"])

for pdf_name in ["R04", "R05"]:
    a = analyze_resume(extract_text_from_pdf(PROJECT_ROOT / "dataset" / "resumes" / f"{pdf_name}.pdf"))
    check(f"{pdf_name}: no technical skills found (resume is non-technical) -> 0% required coverage for all roles",
          all(match_skills(a["skills"], j)["required_coverage"] == 0.0 for j in jobs.values()))

print("\n" + ("ALL STAGE 8 TESTS PASSED" if not failures else f"{len(failures)} TEST(S) FAILED"))
sys.exit(1 if failures else 0)
