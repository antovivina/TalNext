
"""
recommendation.py  (Stage 9)  -  scoring, ranking and improvement suggestions

OVERALL MATCH SCORE (0 - 100) for one role:

    overall = 100 x ( 0.70 x required_skill_coverage
                    + 0.20 x text_similarity_score
                    + 0.10 x preferred_skill_coverage )

  required_skill_coverage : satisfied requirement groups / total requirement groups   (0..1)
  text_similarity_score   : TF-IDF cosine similarity, rescaled so that SIMILARITY_FULL_SCORE
                            (or higher) counts as 1.0                                  (0..1)
  preferred_skill_coverage: matched preferred skills / total preferred skills          (0..1)

WHY THESE WEIGHTS
  70 %  Required skills are the job description's explicit, checkable criteria, so they dominate.
  20 %  Text similarity is a useful second opinion (it notices related wording and domain
        vocabulary that the skill list may not contain) but is noisy, so it is capped at 20 %.
  10 %  Preferred skills are "nice to have" and many are soft skills that resumes rarely state,
        so they only add a small bonus.
  Qualifications and experience are NOT scored: all five job descriptions ask for the same
  thing (a bachelor's degree, 0-2 years), so including them could not change the ranking, and
  years of experience cannot be extracted reliably from resumes. They are only used for advice.

The percentage measures how well a resume's content aligns with a job description.
It is NOT a probability of being hired.
"""

import re

# ---------------------------------------------------------------------------
# Scoring settings (the only "tuning knobs" - all visible here)
# ---------------------------------------------------------------------------
WEIGHTS = {
    "required_skills": 0.70,
    "text_similarity": 0.20,
    "preferred_skills": 0.10,
}

# Raw cosine similarity between a resume and a job description is usually small, because
# resumes and job descriptions are written differently. On the 12 sample resumes x 5 roles
# the highest value observed was about 0.39, for resumes that clearly fit the role.
# So a cosine of 0.40 or more is treated as a "full" similarity score of 1.0.
SIMILARITY_FULL_SCORE = 0.40

# Match levels, judged on the overall percentage.
# Because required skills carry 70 % of the score, ~50 means roughly half the role's
# required skills are covered. These bands are a judgement, not a statistically derived cut-off.
MATCH_LEVELS = [
    (70, "Strong match"),
    (50, "Good match"),
    (35, "Partial match"),
    (0, "Low match"),
]
NO_STRONG_MATCH_BELOW = 35   # below this, we do NOT recommend a role


def get_match_level(overall_percent):
    for minimum, label in MATCH_LEVELS:
        if overall_percent >= minimum:
            return label
    return MATCH_LEVELS[-1][1]


def _percent(fraction):
    return round(fraction * 100, 1)


# ---------------------------------------------------------------------------
# 1. Scoring one role
# ---------------------------------------------------------------------------
def score_role(skill_match, cosine_similarity):
    """
    Combine the three signals into one overall score.
    Returns every component so the result is fully explainable.
    """
    similarity_score = min(cosine_similarity / SIMILARITY_FULL_SCORE, 1.0)

    required_part = WEIGHTS["required_skills"] * skill_match["required_coverage"]
    similarity_part = WEIGHTS["text_similarity"] * similarity_score
    preferred_part = WEIGHTS["preferred_skills"] * skill_match["preferred_coverage"]

    overall = max(0.0, min(100.0, 100 * (required_part + similarity_part + preferred_part)))

    return {
        "overall_match_percent": round(overall, 1),
        "required_skill_coverage_percent": _percent(skill_match["required_coverage"]),
        "preferred_skill_coverage_percent": _percent(skill_match["preferred_coverage"]),
        "text_similarity_raw_percent": _percent(cosine_similarity),
        "text_similarity_score_percent": _percent(similarity_score),
        "points": {
            "required_skills": round(100 * required_part, 1),
            "text_similarity": round(100 * similarity_part, 1),
            "preferred_skills": round(100 * preferred_part, 1),
        },
    }


# ---------------------------------------------------------------------------
# 2. Improvement suggestions
# ---------------------------------------------------------------------------
# Practical action for a missing skill. Looked up by skill name; a generic tip is used otherwise.
SKILL_TIPS = {
    "Python": "Build a small Python project (for example a CLI tool or a data script) and publish it on GitHub.",
    "Java": "Complete a Java project that uses classes and collections, and list it under Projects.",
    "C++": "Solve problems in C++ and show a small project that uses classes and pointers.",
    "C": "Write a few C programs (for example a file or memory exercise) to show low-level fundamentals.",
    "Data Structures & Algorithms": "Practise arrays, linked lists, trees and sorting; mention your problem-solving platform and profile.",
    "OOP": "Show the four OOP principles in one project (encapsulation, inheritance, polymorphism, abstraction).",
    "Database Design": "Design a small relational schema (tables, keys, joins) and describe it in a project.",
    "SQL": "Learn SQL (SELECT, JOIN, GROUP BY) using a free database and add a project that queries real data.",
    "Git": "Keep every project in a Git repository with clear commits.",
    "GitHub": "Publish your projects on GitHub with a README and add the profile link to your resume.",
    "SDLC": "Describe how a project moved through requirements, design, development, testing and release.",
    "HTML": "Build and publish a multi-page static website.",
    "CSS": "Style a responsive page with Flexbox or Grid.",
    "JavaScript": "Add interactive JavaScript features (DOM, fetch API) to a web project.",
    "React": "Build a small React app (components, state, API calls) and deploy it.",
    "Next.js": "Build a small Next.js app with a routed page and an API call.",
    "Node.js": "Create a Node.js server with a few endpoints.",
    "Express.js": "Create a REST API with Express.js (routes, middleware, error handling).",
    "MongoDB": "Add a MongoDB (or SQL) database to a web project.",
    "REST APIs": "Build and document a REST API with CRUD endpoints.",
    "Deployment & Hosting": "Deploy one project online (Vercel, Netlify, Render or a cloud VM) and add the live link.",
    "Cloud Computing": "Learn core cloud concepts (compute, storage, networking, IAM) and host one small project.",
    "AWS": "Use the AWS free tier (EC2, S3) to deploy a project, and consider the AWS Cloud Practitioner certification.",
    "Azure": "Use an Azure free account to deploy a small app, and consider Azure Fundamentals (AZ-900).",
    "Google Cloud Platform": "Deploy a small app on Google Cloud's free tier.",
    "Linux": "Practise the Linux command line (files, permissions, processes) and mention the distribution you used.",
    "System Administration": "Set up and manage a Linux or Windows server in a virtual machine (users, services, backups).",
    "Windows": "Practise Windows administration basics (users, services, PowerShell) in a lab.",
    "Networking": "Learn IP addressing, subnets, DNS and TCP/IP; document a small home-lab network.",
    "Bash/Shell": "Automate a routine task with a Bash or Python script.",
    "Virtualization": "Create virtual machines with VirtualBox or VMware and describe the lab you built.",
    "Docker": "Containerise one of your projects with a Dockerfile.",
    "CI/CD": "Add a GitHub Actions pipeline that tests and builds your project.",
    "Infrastructure as Code": "Provision a small cloud resource with Terraform and keep the code in GitHub.",
    "Terraform": "Provision a small cloud resource with Terraform.",
    "Machine Learning": "Train and evaluate a model on a public dataset (for example with Scikit-learn) and describe the results.",
    "Deep Learning": "Build one neural-network project (image or text classification) and report its accuracy.",
    "Probability": "Review probability fundamentals and mention a project where you used them.",
    "Statistics": "Review descriptive statistics and hypothesis testing; apply them to a dataset project.",
    "Linear Algebra": "Review vectors and matrices and show how you used them in an ML project.",
    "NumPy": "Use NumPy for array computation in a data project.",
    "Pandas": "Clean and analyse a real dataset with Pandas and publish the notebook.",
    "Scikit-learn": "Train and evaluate a classifier or regressor with Scikit-learn.",
    "TensorFlow": "Build one small model with TensorFlow or PyTorch.",
    "PyTorch": "Build one small model with PyTorch or TensorFlow.",
    "Data Preprocessing": "Show how you cleaned and prepared data (missing values, encoding, scaling) in a project.",
    "Data Visualization": "Create charts with Matplotlib or Seaborn and include them in a project write-up.",
    "Generative AI": "Build a small application that uses a generative AI model.",
    "LLMs": "Build a small application that uses a large language model and explain its limitations.",
    "Network Security": "Study network security basics (firewalls, segmentation, common attacks) and document a lab.",
    "Cryptography": "Learn symmetric and public-key cryptography and implement a small encryption demo.",
    "Firewalls": "Configure firewall rules in a lab (for example iptables or pfSense) and document them.",
    "VPN": "Set up a VPN in a lab and describe how it protects traffic.",
    "Vulnerability Assessment": "Run a vulnerability scan on a deliberately vulnerable lab machine and write a short report.",
    "Security Monitoring": "Explore a monitoring tool (for example Wazuh, Snort or Splunk free) and document what you detected.",
    "Ethical Hacking": "Practise on legal platforms (TryHackMe, Hack The Box) and list completed rooms or labs.",
}

COMPUTING_WORDS = re.compile(
    r"computer|information technology|software|data science|artificial intelligence|machine learning|"
    r"cyber|informatics|computing|\bmca\b|\bbca\b|\bit\b", re.IGNORECASE)


def _education_status(resume_analysis):
    """True / False / None (could not tell) - is the detected education computing-related?"""
    education_lines = resume_analysis.get("education", [])
    if not education_lines:
        return None
    return bool(COMPUTING_WORDS.search(" ".join(education_lines)))


def _tip_for_group(group_result):
    """Pick a practical tip for a missing requirement (which may offer alternatives)."""
    options = group_result["options"]
    for option in options:
        if option in SKILL_TIPS:
            tip = SKILL_TIPS[option]
            break
    else:
        tip = f"Add a small project or coursework that uses {options[0]} and list it under Skills and Projects."

    if len(options) > 1:
        return f"Learn any ONE of: {', '.join(options)}. {tip}"
    return tip


def generate_suggestions(role_name, skill_match, job, resume_analysis):
    """
    Build an ordered list of suggestions for one role.
    Every suggestion comes from the actual comparison, nothing is invented.
    """
    suggestions = []

    # 1. Missing required skills (most important). Largest gaps first = listed order in the JD.
    for group in skill_match["missing_required"][:6]:
        suggestions.append({
            "priority": "high", "type": "missing_required_skill", "skill": group["requirement"],
            "message": f"Missing required skill ({group['requirement']}): {_tip_for_group(group)}",
        })

    # 2. Skills the resume implies but never names directly -> make them explicit
    for item in skill_match["matched_required"]:
        if item["match_type"] == "related":
            suggestions.append({
                "priority": "medium", "type": "make_explicit", "skill": item["requirement"],
                "message": (f"Your resume shows {', '.join(item['related_evidence'])}, which suggests "
                            f"{item['matched_with']}. State '{item['matched_with']}' explicitly in your Skills "
                            f"or Projects so recruiters and screening tools see it."),
            })

    # 3. Preferred skills
    missing_preferred = [p["requirement"] for p in skill_match["missing_preferred"]]
    if missing_preferred:
        suggestions.append({
            "priority": "low", "type": "missing_preferred_skill", "skill": ", ".join(missing_preferred[:5]),
            "message": f"Preferred skills not found: {', '.join(missing_preferred[:5])}. These are optional but improve your fit.",
        })

    # 4. Certifications mentioned by the job description
    if job.get("certification_hints") and not resume_analysis.get("certifications"):
        suggestions.append({
            "priority": "low", "type": "certification", "skill": "",
            "message": "No certifications detected. The job description values them: "
                       + " ".join(job["certification_hints"]),
        })

    # 5. Resume content checks (based only on what was detected)
    if not resume_analysis.get("projects"):
        suggestions.append({
            "priority": "medium", "type": "resume_content", "skill": "",
            "message": "No Projects section detected. Entry-level roles rely on projects: add 2-3 with the tools used and results.",
        })
    if not resume_analysis.get("experience"):
        suggestions.append({
            "priority": "low", "type": "resume_content", "skill": "",
            "message": "No Experience section detected. Add internships, hackathons or practical work if you have any.",
        })
    if len(resume_analysis.get("skills", [])) < 5:
        suggestions.append({
            "priority": "medium", "type": "resume_content", "skill": "",
            "message": "Very few recognisable skills were found. List your technical skills clearly in a dedicated Skills section.",
        })

    status = _education_status(resume_analysis)
    if status is False:
        suggestions.append({
            "priority": "low", "type": "education", "skill": "",
            "message": "The job descriptions ask for a Computer Science / IT-related degree. Your detected education does not "
                       "mention a computing field; highlight relevant courses, certifications and projects.",
        })

    return suggestions


# ---------------------------------------------------------------------------
# 3. Putting it together
# ---------------------------------------------------------------------------
def build_scoring_method():
    """Describe the scoring formula in the API output so the result can be explained."""
    return {
        "formula": "overall = 100 x (0.70 x required_skill_coverage + 0.20 x text_similarity_score + 0.10 x preferred_skill_coverage)",
        "weights": dict(WEIGHTS),
        "text_similarity_full_score_cosine": SIMILARITY_FULL_SCORE,
        "match_levels": [{"minimum_percent": m, "label": label} for m, label in MATCH_LEVELS],
        "no_strong_match_below_percent": NO_STRONG_MATCH_BELOW,
        "notes": [
            "Text similarity = TF-IDF cosine similarity (not a trained model).",
            "Required skills use requirement groups: 'A or B' counts once and is met by either skill.",
            "Qualifications and experience are not scored; they only inform suggestions.",
            "The percentage measures resume-to-job-description alignment, not the chance of being hired.",
        ],
    }


def rank_roles(role_results):
    """Sort best first. Ties are broken by required coverage, then by name, so results are repeatable."""
    return sorted(
        role_results,
        key=lambda r: (-r["overall_match_percent"], -r["required_skill_coverage_percent"], r["role_name"]),
    )


def build_best_match(ranked_roles):
    best = ranked_roles[0]
    percent = best["overall_match_percent"]
    recommended = percent >= NO_STRONG_MATCH_BELOW
    if recommended:
        message = f"Best matching role: {best['role_name']} ({percent}% - {best['match_level']})."
    else:
        message = (f"No sufficiently strong match was found. The closest role is {best['role_name']} "
                   f"at {percent}%, which is below the {NO_STRONG_MATCH_BELOW}% threshold, so no role is recommended.")
    return {
        "role_key": best["role_key"],
        "role_name": best["role_name"],
        "overall_match_percent": percent,
        "match_level": best["match_level"],
        "recommended": recommended,
        "message": message,
    }


def recommend(resume_analysis, raw_resume_text, jobs, job_vectorizer):
    """
    Score the resume against every role, rank the roles and build suggestions.

    resume_analysis : output of resume_analyzer.analyze_resume()
    raw_resume_text : the raw extracted resume text (used for TF-IDF)
    jobs            : {role_key: job analysis} from jd_analyzer.load_all_job_descriptions()
    job_vectorizer  : a fitted feature_extraction.JobVectorizer
    """
    # imported here so this file can be read on its own
    from backend.matcher import compute_text_similarities, match_skills

    resume_vector = job_vectorizer.transform_resume(raw_resume_text)
    similarities = compute_text_similarities(job_vectorizer, resume_vector)

    role_results = []
    for role_key, job in jobs.items():
        skill_match = match_skills(resume_analysis["skills"], job)
        scores = score_role(skill_match, similarities[role_key])

        role_results.append({
            "role_key": role_key,
            "role_name": job["role_name"],
            **scores,
            "match_level": get_match_level(scores["overall_match_percent"]),
            "matched_required_skills": skill_match["matched_required"],
            "missing_required_skills": skill_match["missing_required"],
            "matched_preferred_skills": skill_match["matched_preferred"],
            "missing_preferred_skills": skill_match["missing_preferred"],
            "required_skills_total": skill_match["required_total"],
            "preferred_skills_total": skill_match["preferred_total"],
            "top_matching_terms": job_vectorizer.top_shared_terms(resume_vector, role_key),
            "suggestions": generate_suggestions(job["role_name"], skill_match, job, resume_analysis),
        })

    ranked = rank_roles(role_results)
    for position, result in enumerate(ranked, start=1):
        result["rank"] = position

    return {
        "scoring_method": build_scoring_method(),
        "roles": ranked,
        "best_match": build_best_match(ranked),
    }
