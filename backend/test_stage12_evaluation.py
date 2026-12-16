"""
test_stage12_evaluation.py - Stage 12: end-to-end evaluation of the matching pipeline.

Run from the project root:   python backend/test_stage12_evaluation.py

It checks: all 12 resumes, empty/no-skill/multi-role resumes, alternative skills, the scoring
formula (recomputed independently), ranking, repeatability, extraction accuracy against a
hand-written answer key (evaluation_gold.py) and that the output makes no unsupported claims.
"""

import re
import sys
from pathlib import Path

import pipeline
from evaluation_gold import GOLD_PRESENT, KNOWN_FALSE_POSITIVES, KNOWN_MISSES
from recommendation import NO_STRONG_MATCH_BELOW, WEIGHTS, SIMILARITY_FULL_SCORE
from resume_parser import ResumeParseError, extract_text_from_pdf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESUME_FOLDER = PROJECT_ROOT / "dataset" / "resumes"
failures = []


def check(description, condition, detail=""):
    print(("[PASS] " if condition else "[FAIL] ") + description + ("" if condition else f"   -> {detail}"))
    if not condition:
        failures.append(description)


context = pipeline.load_context()
check("all 5 job descriptions loaded, pipeline ready", context.ready, str(context.problems))

raw_texts = {p.stem: extract_text_from_pdf(p) for p in sorted(RESUME_FOLDER.glob("R*.pdf"))}
results = {name: pipeline.analyze_resume_text(text, context, name) for name, text in raw_texts.items()}
check("all 12 sample resumes extracted and analysed", len(results) == 12)

# ---------------------------------------------------------------------------
print("\n--- A. Structure, ranges and ranking (all 12 resumes) ---")
problems = []
for name, d in results.items():
    roles = d["roles"]
    scores = [r["overall_match_percent"] for r in roles]
    if sorted(r["role_key"] for r in roles) != sorted(context.jobs):
        problems.append(f"{name}: not all five roles evaluated")
    if not all(0 <= s <= 100 for s in scores):
        problems.append(f"{name}: score outside 0-100")
    for r in roles:
        for key in ("required_skill_coverage_percent", "preferred_skill_coverage_percent",
                    "text_similarity_raw_percent", "text_similarity_score_percent"):
            if not 0 <= r[key] <= 100:
                problems.append(f"{name}/{r['role_key']}: {key} outside 0-100")
    if scores != sorted(scores, reverse=True):
        problems.append(f"{name}: not sorted by score")
    if [r["rank"] for r in roles] != [1, 2, 3, 4, 5]:
        problems.append(f"{name}: ranks not 1..5")
    if d["best_match"]["role_key"] != roles[0]["role_key"] or d["best_match"]["overall_match_percent"] != scores[0]:
        problems.append(f"{name}: best match is not the top-ranked role")
check("every resume: all five roles evaluated, every percentage 0-100, ranks 1-5 consistent with scores, best = rank 1",
      not problems, "; ".join(problems))

# ---------------------------------------------------------------------------
print("\n--- B. The scoring formula, recomputed independently from the reported parts ---")
problems = []
for name, d in results.items():
    for r in d["roles"]:
        req = len(r["matched_required_skills"]) / r["required_skills_total"]
        pref = len(r["matched_preferred_skills"]) / r["preferred_skills_total"] if r["preferred_skills_total"] else 0.0
        sim = min(r["text_similarity_raw_percent"] / 100 / SIMILARITY_FULL_SCORE, 1.0)
        expected = 100 * (WEIGHTS["required_skills"] * req + WEIGHTS["text_similarity"] * sim + WEIGHTS["preferred_skills"] * pref)
        if abs(expected - r["overall_match_percent"]) > 0.15:       # 0.15 allows for rounding of the raw similarity
            problems.append(f"{name}/{r['role_key']}: expected {expected:.2f}, reported {r['overall_match_percent']}")
        if abs(req * 100 - r["required_skill_coverage_percent"]) > 0.06:
            problems.append(f"{name}/{r['role_key']}: required coverage mismatch")
check("overall = 100 x (0.70 required + 0.20 similarity + 0.10 preferred) holds for all 60 resume-role pairs",
      not problems, "; ".join(problems[:3]))

# ---------------------------------------------------------------------------
print("\n--- C. Matched / missing skills are accurate (independent word-search oracle) ---")
# A deliberately simple second opinion: search the raw resume text for the canonical skill name.
SKIP = {"C", "Go", "R"}      # too ambiguous for a plain text search


def literally_in_text(skill, text):
    if skill in SKIP:
        return False
    pattern = r"(?<![A-Za-z0-9+#])" + re.escape(skill) + r"(?![A-Za-z0-9+#])"
    return re.search(pattern, text, re.IGNORECASE) is not None


problems = []
checked_missing = checked_matched = 0
for name, d in results.items():
    text = raw_texts[name]
    skills = set(d["skills"]["all"])
    for r in d["roles"]:
        for item in r["missing_required_skills"] + r["missing_preferred_skills"]:
            checked_missing += 1
            for option in item["options"]:
                if literally_in_text(option, text):
                    problems.append(f"{name}/{r['role_key']}: '{option}' is in the resume but reported missing")
        for item in r["matched_required_skills"] + r["matched_preferred_skills"]:
            checked_matched += 1
            if item["match_type"] == "direct" and item["matched_with"] not in skills:
                problems.append(f"{name}/{r['role_key']}: direct match '{item['matched_with']}' not among extracted skills")
            if item["match_type"] == "related" and not set(item["related_evidence"]) <= skills:
                problems.append(f"{name}/{r['role_key']}: related evidence not among extracted skills")
            if item["match_type"] == "related" and item["matched_with"] in skills:
                problems.append(f"{name}/{r['role_key']}: '{item['matched_with']}' marked related but is direct")
check(f"no skill is reported missing while its name appears in the resume ({checked_missing} missing items checked)",
      not [p for p in problems if "reported missing" in p], "; ".join(problems[:3]))
check(f"every matched skill is backed by an extracted skill ({checked_matched} matched items checked)",
      not [p for p in problems if "reported missing" not in p], "; ".join(problems[:3]))

# ---------------------------------------------------------------------------
print("\n--- D. Skill extraction vs the hand-written answer key (evaluation_gold.py) ---")
tp = fp = fn = 0
unexpected = []
for name in sorted(results):
    extracted = set(results[name]["skills"]["all"])
    gold = set(GOLD_PRESENT[name])
    wrong_extra, missed = extracted - gold, gold - extracted
    tp += len(extracted & gold)
    fp += len(wrong_extra)
    fn += len(missed)
    if wrong_extra != set(KNOWN_FALSE_POSITIVES.get(name, {})):
        unexpected.append(f"{name}: false positives {sorted(wrong_extra)} differ from the documented list")
    if missed != set(KNOWN_MISSES.get(name, {})):
        unexpected.append(f"{name}: misses {sorted(missed)} differ from the documented list")
precision, recall = tp / (tp + fp), tp / (tp + fn)
print(f"       true positives={tp}  false positives={fp}  misses={fn}  ->  precision={precision:.3f}  recall={recall:.3f}")
check("the extractor's mistakes are exactly the documented ones (no new errors, no undocumented fixes)",
      not unexpected, "; ".join(unexpected))
check("extraction precision >= 0.90 and recall >= 0.90 on the 12 labelled resumes", precision >= 0.90 and recall >= 0.90)

# ---------------------------------------------------------------------------
print("\n--- E. Alternative skills, tested through the whole pipeline with small synthetic resumes ---")


def synthetic(skills_line):
    return ("Test Candidate\nSUMMARY\nStudent seeking an entry-level role.\nSKILLS\n" + skills_line +
            "\nEDUCATION\nB.Tech in Computer Science, 2025\n")


def role(result, key):
    return next(r for r in result["roles"] if r["role_key"] == key)


def matched_with(result, key, requirement):
    for item in role(result, key)["matched_required_skills"]:
        if item["requirement"] == requirement:
            return item["matched_with"]
    return None


cases = [
    ("only Azure satisfies 'AWS or Azure or Google Cloud Platform'", "Azure", "cloud_engineer",
     "AWS or Azure or Google Cloud Platform", "Azure"),
    ("only Google Cloud also satisfies it", "Google Cloud", "cloud_engineer",
     "AWS or Azure or Google Cloud Platform", "Google Cloud Platform"),
    ("only Next.js satisfies 'React or Next.js'", "Next.js", "full_stack_developer", "Next.js or React", "Next.js"),
    ("only React satisfies 'React or Next.js'", "React", "full_stack_developer", "Next.js or React", "React"),
    ("only TensorFlow satisfies 'TensorFlow or PyTorch'", "TensorFlow", "ai_ml_engineer", "PyTorch or TensorFlow", "TensorFlow"),
    ("only PyTorch satisfies 'TensorFlow or PyTorch'", "PyTorch", "ai_ml_engineer", "PyTorch or TensorFlow", "PyTorch"),
    ("only C satisfies 'C, C++ or Java'", "C", "software_developer", "C or C++ or Java", "C"),
    ("only Java satisfies 'C, C++ or Java'", "Java", "software_developer", "C or C++ or Java", "Java"),
    ("only C++ satisfies 'C, C++ or Python' (cybersecurity)", "C++", "cybersecurity_engineer", "C or C++ or Python", "C++"),
    ("only MongoDB satisfies 'MongoDB or SQL'", "MongoDB", "full_stack_developer", "MongoDB or SQL", "MongoDB"),
    ("only Bash satisfies 'Bash or Python'", "Bash", "cloud_engineer", "Bash/Shell or Python", "Bash/Shell"),
]
for description, skills_line, role_key, requirement, expected_option in cases:
    result = pipeline.analyze_resume_text(synthetic(skills_line), context)
    check(description, matched_with(result, role_key, requirement) == expected_option,
          f"got {matched_with(result, role_key, requirement)}")

both = pipeline.analyze_resume_text(synthetic("React, Next.js, AWS, Azure"), context)
fs = role(both, "full_stack_developer")
check("having BOTH React and Next.js counts the requirement once (matched 1 of 1 group, not 2)",
      sum(1 for m in fs["matched_required_skills"] if m["requirement"] == "Next.js or React") == 1
      and fs["required_skills_total"] == len(context.jobs["full_stack_developer"]["required_skill_groups"]))

none = pipeline.analyze_resume_text(synthetic("Excel, Word"), context)
check("a resume with none of the alternatives leaves the group missing",
      matched_with(none, "cloud_engineer", "AWS or Azure or Google Cloud Platform") is None
      and any(m["requirement"] == "AWS or Azure or Google Cloud Platform" for m in role(none, "cloud_engineer")["missing_required_skills"]))

# ---------------------------------------------------------------------------
print("\n--- F. Edge cases: empty text, no skills, skills spanning several roles ---")
for label, text in [("empty string", ""), ("only whitespace", "  \n \t "), ("None", None)]:
    try:
        pipeline.analyze_resume_text(text, context)
        check(f"empty resume text ({label}) is rejected", False)
    except ResumeParseError:
        check(f"empty resume text ({label}) is rejected with a clear error", True)

no_skill = pipeline.analyze_resume_text("Jane Doe\nSUMMARY\nExperienced cook and restaurant manager who loves gardening.\n", context)
check("text with no technical skills: still scores all five roles, not recommended, warning shown",
      len(no_skill["roles"]) == 5 and no_skill["best_match"]["recommended"] is False and len(no_skill["warnings"]) > 0)
check("text with no technical skills: every role is below the threshold and has 0% required coverage",
      all(r["overall_match_percent"] < NO_STRONG_MATCH_BELOW and r["required_skill_coverage_percent"] == 0 for r in no_skill["roles"]))

multi = pipeline.analyze_resume_text(synthetic(
    "Python, Java, SQL, Git, GitHub, HTML, CSS, JavaScript, React, Node.js, Docker, AWS, Linux, TensorFlow, "
    "Scikit-learn, Pandas, NumPy, Networking, Cryptography, Network Security"), context)
covered = [r for r in multi["roles"] if r["required_skill_coverage_percent"] >= 25]
check(f"a resume spanning many areas gets meaningful scores for several roles ({len(covered)} roles >= 25% required coverage)",
      len(covered) >= 4)
scores = [r["overall_match_percent"] for r in multi["roles"]]
check("multi-role resume: scores differ by role and the ranking is sorted", len(set(scores)) > 1 and scores == sorted(scores, reverse=True))

# ---------------------------------------------------------------------------
print("\n--- G. Repeatability ---")
again = {name: pipeline.analyze_resume_text(raw_texts[name], context, name) for name in reversed(list(raw_texts))}
check("analysing all 12 resumes again, in reverse order, gives identical results",
      all(again[name] == results[name] for name in results))
fresh_context = pipeline.load_context()
check("rebuilding the TF-IDF model from scratch gives identical results",
      all(pipeline.analyze_resume_text(raw_texts[n], fresh_context, n) == results[n] for n in ("R01", "R06", "R09")))

# ---------------------------------------------------------------------------
print("\n--- H. No unsupported claims ---")
problems = []
for name, d in results.items():
    best = d["best_match"]
    if best["recommended"] != (best["overall_match_percent"] >= NO_STRONG_MATCH_BELOW):
        problems.append(f"{name}: 'recommended' flag disagrees with the threshold")
    if not best["recommended"] and "best matching role" in best["message"].lower():
        problems.append(f"{name}: claims a best match although none is recommended")
    if "not a probability of being hired" not in d["disclaimer"].lower():
        problems.append(f"{name}: disclaimer missing")
    if any(word in str(d["scoring_method"]).lower() for word in ("probability of getting", "chance of getting hired", "will be hired")):
        problems.append(f"{name}: scoring description makes a hiring claim")
    for r in d["roles"]:
        for suggestion in r["suggestions"]:
            if suggestion["type"] == "missing_required_skill" and suggestion["skill"] not in {m["requirement"] for m in r["missing_required_skills"]}:
                problems.append(f"{name}/{r['role_key']}: suggestion for a skill that is not actually missing")
check("recommendation flag matches the threshold; no best-match claim without a recommendation; disclaimer always present",
      not problems, "; ".join(problems[:3]))
text_flat = str(results["R04"]["scoring_method"]).lower()
check("the method is described as similarity-based, not as a trained or deep-learning model",
      "not a trained model" in text_flat and "deep" not in text_flat.replace("not a trained model", ""))

print("\n" + ("ALL STAGE 12 TESTS PASSED" if not failures else f"{len(failures)} TEST(S) FAILED"))
sys.exit(1 if failures else 0)
