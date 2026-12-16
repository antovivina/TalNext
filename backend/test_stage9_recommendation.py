"""
test_stage9_recommendation.py - tests Stage 9 (scoring, ranking, suggestions).
Run from the project root:   python backend/test_stage9_recommendation.py
"""

import json
import sys
from pathlib import Path

from resume_parser import extract_text_from_pdf
from resume_analyzer import analyze_resume
from jd_analyzer import load_all_job_descriptions
from feature_extraction import JobVectorizer
from matcher import match_skills
from recommendation import (recommend, score_role, WEIGHTS, SIMILARITY_FULL_SCORE,
                            NO_STRONG_MATCH_BELOW, get_match_level)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
failures = []


def check(description, condition):
    print(("[PASS] " if condition else "[FAIL] ") + description)
    if not condition:
        failures.append(description)


def coverage(required, preferred=0.0):
    return {"required_coverage": required, "preferred_coverage": preferred}


print("--- A. The scoring formula (hand-calculated examples) ---")
check("weights add up to exactly 1.0", abs(sum(WEIGHTS.values()) - 1.0) < 1e-9)

# Worked example:  required 50 %, preferred 50 %, cosine 0.20 (= 0.20 / 0.40 = 50 % similarity score)
# 100 x (0.70 x 0.5 + 0.20 x 0.5 + 0.10 x 0.5) = 35 + 10 + 5 = 50.0
s = score_role(coverage(0.5, 0.5), 0.20)
check("worked example: 0.70x0.5 + 0.20x0.5 + 0.10x0.5 -> 50.0", s["overall_match_percent"] == 50.0)
check("worked example: points are 35.0 + 10.0 + 5.0",
      (s["points"]["required_skills"], s["points"]["text_similarity"], s["points"]["preferred_skills"]) == (35.0, 10.0, 5.0))
check("everything perfect -> 100", score_role(coverage(1.0, 1.0), SIMILARITY_FULL_SCORE)["overall_match_percent"] == 100.0)
check("cosine above the full-score value is capped (cannot exceed 100)", score_role(coverage(1.0, 1.0), 0.95)["overall_match_percent"] == 100.0)
check("everything zero -> 0", score_role(coverage(0.0, 0.0), 0.0)["overall_match_percent"] == 0.0)
check("required skills dominate: 100% required, nothing else -> 70",
      score_role(coverage(1.0, 0.0), 0.0)["overall_match_percent"] == 70.0)
check("similarity alone can add at most 20", score_role(coverage(0.0, 0.0), 1.0)["overall_match_percent"] == 20.0)
check("preferred alone can add at most 10", score_role(coverage(0.0, 1.0), 0.0)["overall_match_percent"] == 10.0)
check("match level names", get_match_level(80) == "Strong match" and get_match_level(55) == "Good match"
      and get_match_level(40) == "Partial match" and get_match_level(10) == "Low match")

print("\n--- B. Full recommendation for all 12 sample resumes ---")
jobs, problems = load_all_job_descriptions()
jv = JobVectorizer().fit(jobs)
outputs = {}

for pdf in sorted((PROJECT_ROOT / "dataset" / "resumes").glob("R*.pdf")):
    raw = extract_text_from_pdf(pdf)
    analysis = analyze_resume(raw)
    result = recommend(analysis, raw, jobs, jv)
    outputs[pdf.stem] = result
    roles = result["roles"]
    percents = [r["overall_match_percent"] for r in roles]
    name = pdf.stem

    problems_found = []
    if len(roles) != 5 or {r["role_key"] for r in roles} != set(jobs):
        problems_found.append("not all 5 roles present")
    if not all(0 <= p <= 100 for p in percents):
        problems_found.append("score outside 0-100")
    if percents != sorted(percents, reverse=True):
        problems_found.append("not sorted high to low")
    if [r["rank"] for r in roles] != [1, 2, 3, 4, 5]:
        problems_found.append("ranks are not 1..5")
    if result["best_match"]["role_key"] != roles[0]["role_key"]:
        problems_found.append("best match is not rank 1")
    for r in roles:
        total_points = sum(r["points"].values())
        if abs(total_points - r["overall_match_percent"]) > 0.2:
            problems_found.append(f"points do not add up for {r['role_name']}")
        if len(r["matched_required_skills"]) + len(r["missing_required_skills"]) != r["required_skills_total"]:
            problems_found.append(f"matched+missing != total for {r['role_name']}")
        matched_names = {m["requirement"] for m in r["matched_required_skills"]}
        missing_names = {m["requirement"] for m in r["missing_required_skills"]}
        if matched_names & missing_names:
            problems_found.append(f"a skill is both matched and missing for {r['role_name']}")
        if len(r["suggestions"]) == 0 and r["missing_required_skills"]:
            problems_found.append(f"no suggestions despite missing skills for {r['role_name']}")
    check(f"{name}: {result['best_match']['message']}" if not problems_found else f"{name}: {problems_found}",
          not problems_found)

print("\n--- C. Consistency and behaviour ---")
first = json.dumps(outputs["R06"], sort_keys=True)
raw06 = extract_text_from_pdf(PROJECT_ROOT / "dataset" / "resumes" / "R06.pdf")
second = json.dumps(recommend(analyze_resume(raw06), raw06, jobs, jv), sort_keys=True)
check("same resume scored twice gives exactly the same result", first == second)

# Removing skills must lower the skill-coverage part of the score
analysis06 = analyze_resume(raw06)
cloud_job = jobs["cloud_engineer"]
full = match_skills(analysis06["skills"], cloud_job)


def docker_item(skills):
    result = match_skills(skills, cloud_job)
    return next(x for x in result["matched_required"] + result["missing_required"] if x["requirement"] == "Docker")


check("R06 has Docker directly -> 'Docker' requirement is a direct match",
      docker_item(analysis06["skills"])["match_type"] == "direct")

without_docker = [s for s in analysis06["skills"] if s != "Docker"]
check("without Docker, Kubernetes still counts as RELATED evidence (shown as 'related', not hidden)",
      docker_item(without_docker)["match_type"] == "related" and docker_item(without_docker)["related_evidence"] == ["Kubernetes"])

without_both = [s for s in analysis06["skills"] if s not in ("Docker", "Kubernetes")]
reduced = match_skills(without_both, cloud_job)
check("without Docker AND Kubernetes, Cloud required coverage drops (scores respond to content)",
      reduced["required_coverage"] < full["required_coverage"] and docker_item(without_both)["satisfied"] is False)

for name in ["R04", "R05"]:
    best = outputs[name]["best_match"]
    check(f"{name} (non-technical resume): no role is recommended (best is {best['overall_match_percent']}%)",
          best["recommended"] is False and best["overall_match_percent"] < NO_STRONG_MATCH_BELOW)

recommended_count = sum(1 for o in outputs.values() if o["best_match"]["recommended"])
check(f"the system does not force a recommendation: {12 - recommended_count} of 12 resumes got 'no strong match'",
      recommended_count < 12)

print("\n--- D. Expected best roles, judged from the resume content (R06 cloud, R07 AI/ML, R08 security, R01/R02/R11 web) ---")
expectations = {"R06": "cloud_engineer", "R07": "ai_ml_engineer", "R08": "cybersecurity_engineer",
                "R01": "full_stack_developer", "R02": "full_stack_developer", "R11": "full_stack_developer"}
for name, expected_role in expectations.items():
    actual = outputs[name]["best_match"]["role_key"]
    check(f"{name}: best role is {expected_role}", actual == expected_role)

print("\n--- E. Example breakdown for R06 (Cloud Engineer) ---")
r = next(x for x in outputs["R06"]["roles"] if x["role_key"] == "cloud_engineer")
print(f"required coverage  : {len(r['matched_required_skills'])}/{r['required_skills_total']} = {r['required_skill_coverage_percent']}%")
print(f"preferred coverage : {len(r['matched_preferred_skills'])}/{r['preferred_skills_total']} = {r['preferred_skill_coverage_percent']}%")
print(f"cosine similarity  : {r['text_similarity_raw_percent']}%  -> similarity score {r['text_similarity_score_percent']}%")
print(f"points             : {r['points']}  => overall {r['overall_match_percent']}%")
print("missing required   :", [m["requirement"] for m in r["missing_required_skills"]])
print("first suggestions  :")
for s in r["suggestions"][:3]:
    print("   -", s["message"])

print("\n" + ("ALL STAGE 9 TESTS PASSED" if not failures else f"{len(failures)} TEST(S) FAILED"))
sys.exit(1 if failures else 0)
