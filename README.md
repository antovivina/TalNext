# ResumeMatch AI

**Intelligent resume analysis and job recommendation - backend (Python, FastAPI)**

Upload a PDF resume. The system extracts its text, finds the candidate's skills, education, experience, projects and
certifications, compares the resume with five entry-level technology job descriptions, and returns a match percentage
for each role, the best-matching role, matched and missing skills, and practical suggestions for improvement.

> **What the percentage means:** it measures how closely the *content of the resume aligns with a job description*.
> It is **not** the probability of getting hired. The method is **similarity-based NLP** (TF-IDF + cosine similarity +
> skill matching). It is **not** a trained classifier and **not** deep learning.

This repository contains the **backend**. The frontend is developed separately and talks to the API described below.

---

## 1. Features

- Upload one PDF resume and get a complete analysis as JSON (`POST /analyze`).
- Works with different resume layouts and section names (it does not depend on one template).
- Extracts: name, skills (technical and soft), education, experience, projects, certifications.
- Scores the resume against **five roles**: Software Developer, Full Stack Developer, Cloud Engineer, AI/ML Engineer, Cybersecurity Engineer.
- Ranks all five roles and names the best match. If no role is a strong match it says so instead of forcing a recommendation.
- Lists matched skills, missing skills, preferred skills and improvement suggestions for every role.
- Understands alternatives: "React **or** Next.js", "AWS **or** Azure **or** GCP", "TensorFlow **or** PyTorch" count as one requirement.
- Explainable scores: the response shows exactly how many points came from each signal.
- Clear errors for invalid, empty, corrupted, password-protected, image-only and oversized files.
- Uploaded files are processed in a temporary folder and deleted immediately; nothing is stored.
- Interactive documentation (Swagger) at `/docs`; CORS enabled for a separate frontend.

## 2. Technology stack

| Purpose | Technology |
|---|---|
| Language | Python 3.13 |
| PDF text extraction | PyMuPDF |
| Text preprocessing | NLTK (stop words), regular expressions |
| Machine learning / similarity | scikit-learn (TF-IDF, cosine similarity), NumPy |
| Evaluation reports | pandas |
| API | FastAPI, Uvicorn, python-multipart |
| API tests | FastAPI TestClient with `httpx2` |

No paid services, no external APIs, no LLM calls, no TensorFlow/PyTorch.

## 3. Project structure

```
ResumeMatch-AI/
|-- backend/
|   |-- main.py                  API routes only (POST /analyze, GET /), CORS, error handling
|   |-- pipeline.py              The whole analysis in one place (no web code)
|   |-- schemas.py               JSON response models (also drive the Swagger docs)
|   |-- resume_parser.py         Stage 3  PDF -> text (PyMuPDF), rejects bad PDFs
|   |-- text_preprocessing.py    Stage 4  cleaning, tokenizing, stop words, normalising
|   |-- skills_vocabulary.py     Stage 5  the skill dictionary, aliases and matching rules
|   |-- skill_extractor.py       Stage 5  finds skills in any text
|   |-- resume_analyzer.py       Stage 5  sections, name, education, experience, projects, certifications
|   |-- jd_analyzer.py           Stage 6  reads the five job descriptions into requirement groups
|   |-- feature_extraction.py    Stage 7  TF-IDF vectorizer
|   |-- matcher.py               Stage 8  cosine similarity + skill matching
|   |-- recommendation.py        Stage 9  scoring, ranking, suggestions
|   |-- evaluation_gold.py       Stage 12 hand-written answer key for the 12 sample resumes
|   |-- evaluate_resumes.py      Stage 12 writes EVALUATION_REPORT.md and evaluation_results.csv
|   |-- run_all_tests.py         Runs every test script and prints one summary
|   |-- test_*.py                Test scripts (see section 11)
|   `-- requirements.txt
|-- dataset/
|   |-- resumes/                 R01.pdf ... R12.pdf  (12 sample resumes)
|   `-- job_descriptions/        software_developer.txt, full_stack_developer.txt, cloud_engineer.txt,
|                                ai_ml_engineer.txt, cybersecurity_engineer.txt
|-- frontend/                    (developed separately; not part of this backend delivery)
|-- EVALUATION_REPORT.md         Results for the 12 sample resumes
|-- evaluation_results.csv       The same results as numbers (60 rows)
|-- README.md
`-- .gitignore
```

## 4. How the analysis works

```
PDF upload
  |  1. resume_parser        PDF -> raw text            (rejects corrupted, empty, scanned, password-protected files)
  |  2. resume_analyzer      raw text -> name, sections, skills, education, experience, projects, certifications
  |  3. jd_analyzer          the 5 job descriptions -> requirement groups, preferred skills (loaded once at start-up)
  |  4. feature_extraction   resume + jobs -> TF-IDF vectors (one shared vocabulary)
  |  5. matcher              cosine similarity + skill matching, for each of the 5 roles
  |  6. recommendation       weighted score, ranking, best match, suggestions
  v
JSON response
```

The raw resume text and the preprocessed text are kept separate: skills and sections are found in the raw text,
and only the TF-IDF step uses the cleaned tokens. Cleaning keeps technical terms such as `C++`, `C#`, `.NET`,
`Node.js`, `CI/CD` and `scikit-learn` intact.

### TF-IDF and cosine similarity in simple words

**TF-IDF** turns text into numbers. Each word (and two-word phrase) gets a weight: high if it appears often in a
document but is rare across the job descriptions (for example *terraform* or *tensorflow*), low if it appears in
almost every job description (for example *python* or *git*). Each document becomes a list of numbers (a vector).
The vectorizer learns its vocabulary from the five job descriptions only and then converts every resume with the
**same** vocabulary, so everything is comparable. This is counting and weighting words; nothing is trained and nothing
is predicted.

**Cosine similarity** compares two such vectors by the angle between them. 1.0 means the same word profile, 0.0 means
nothing in common. Resumes and job descriptions are written differently, so real values are small (the highest seen on
the sample resumes is about 0.39).

### Skill matching and recommendation logic

- A **skill vocabulary** (`skills_vocabulary.py`) with aliases (JS = JavaScript, k8s = Kubernetes) is used for both
  resumes and job descriptions, so equal skills are treated equally.
- Every requirement in a job description is a **group**. A group counts **once** and is met by **any** skill in it:
  `React or Next.js` is met by React alone; having both does not count twice.
- If a resume does not name a skill but names a specific tool for it, the requirement is met and labelled **related**
  (for example PyTorch for Deep Learning, PostgreSQL for SQL). The rules are in `RELATED_EVIDENCE` and can be edited.
- A line such as "IaC basics (e.g., Terraform)" is one requirement: the concept **or** the example tool.
- Missing required skills produce prioritised suggestions with a concrete action. Extra suggestions appear when a
  skill is only implied, when preferred skills or certifications are missing, or when Projects/Experience sections
  were not found.
- If the best role scores below **35%**, no role is recommended and the response says so.

## 5. Scoring formula

```
overall = 100 x ( 0.70 x required_skill_coverage
                + 0.20 x text_similarity_score
                + 0.10 x preferred_skill_coverage )
```

| Component | Meaning | Weight | Why |
|---|---|---|---|
| Required skill coverage | satisfied requirement groups / all requirement groups | 70% | explicit, checkable criteria of the job |
| Text similarity score | TF-IDF cosine similarity, where 0.40 or more counts as 1.0 | 20% | notices related wording, but is noisy |
| Preferred skill coverage | matched preferred skills / all preferred skills | 10% | "nice to have"; many are soft skills |

The result is always between 0 and 100. Match levels: 70+ Strong, 50-69 Good, 35-49 Partial, below 35 Low
(and not recommended). Qualifications and years of experience are **not** scored: all five job descriptions ask for
the same degree and 0-2 years, so they could not change the ranking, and years of experience cannot be extracted reliably.

**Worked example** (sample resume R06, Cloud Engineer):

| Step | Calculation | Result |
|---|---|---|
| Required coverage | 8 of 12 requirements met | 66.7% |
| Preferred coverage | 2 of 3 met | 66.7% |
| Cosine similarity | 0.361, divided by 0.40 and capped at 1 | 90.3% |
| Points | 0.70 x 66.7 = 46.7;  0.20 x 90.3 = 18.1;  0.10 x 66.7 = 6.7 | |
| **Overall** | 46.7 + 18.1 + 6.7 | **71.4% (Strong match)** |

The scaling value (0.40) and the level thresholds were chosen by judgement from the 12 sample resumes, not by
statistical training. They are constants at the top of `recommendation.py`.

## 6. Installation (Windows PowerShell)

Requirements: Windows, Python 3.13 (check with `python --version`), internet access for the first install.

```powershell
# 1. Go to the project folder
cd C:\Users\<your-name>\Desktop\ResumeMatch-AI

# 2. Create the virtual environment (once)
python -m venv venv

# 3. Activate it (every new terminal)
.\venv\Scripts\Activate.ps1
```

If PowerShell says scripts are disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.
Your prompt should now start with `(venv)`.

```powershell
# 4. Install the dependencies
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt

# 5. Check that everything is consistent
python -m pip check
```

Expected output of the last command: `No broken requirements found.`
The first run downloads NLTK's stop-word list (needs internet, a few seconds). If it cannot be downloaded,
the program falls back to scikit-learn's stop-word list and keeps working.

## 7. Running the backend

From the project root, with `(venv)` active:

```powershell
python -m uvicorn main:app --app-dir backend --reload
```

You should see `Uvicorn running on http://127.0.0.1:8000`. Stop it with `Ctrl + C`.

- Health check: <http://127.0.0.1:8000/> (shows `"status": "running"` and `"ready": true`)
- Interactive documentation (Swagger): <http://127.0.0.1:8000/docs>

### Analysing a resume

**Option A - Swagger (easiest):** open `/docs`, click `POST /analyze`, click **Try it out**, choose a PDF in the
`file` field, click **Execute**. The JSON result appears below.

**Option B - curl.exe (included with Windows 10/11):**

```powershell
curl.exe -X POST "http://127.0.0.1:8000/analyze" -F "file=@dataset/resumes/R06.pdf"
```

Use `curl.exe`, not `curl`: in PowerShell 5, `curl` is an alias of a different command.

**Option C - PowerShell 7 or later:**

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/analyze -Method Post -Form @{ file = Get-Item .\dataset\resumes\R06.pdf }
```

> The API itself, the curl request and all tests were run during development on Linux with Python 3.13.9. The
> PowerShell commands above were not executed on Windows by the author of this document; if one fails, use Swagger.

## 8. API reference

### `GET /` - health check
Returns `status`, `version`, `ready` (true when all five job descriptions loaded), `job_descriptions_loaded`, `roles`, `problems`.

### `POST /analyze` - analyse one resume
Send `multipart/form-data` with one field named **`file`** containing a `.pdf` (default limit 10 MB).

| HTTP | `error` code | When |
|---|---|---|
| 200 | - | success |
| 400 | `no_file` | no file field sent |
| 400 | `empty_file` | file has zero bytes |
| 413 | `file_too_large` | larger than the limit |
| 415 | `unsupported_file_type` | extension is not `.pdf` |
| 422 | `not_a_pdf` | named `.pdf` but is not a PDF |
| 422 | `corrupted_pdf` | cannot be opened |
| 422 | `password_protected_pdf` | needs a password |
| 422 | `no_extractable_text` | image-only / scanned PDF (OCR is not implemented) |
| 422 | `insufficient_text` | fewer than 100 characters of text |
| 503 | `job_descriptions_unavailable` | a job description file is missing or empty on the server |
| 500 | `internal_error` | unexpected problem (details are only in the server log) |

Every error has the same shape: `{"error": "<code>", "message": "<readable text>"}`.

### Response (shortened real example for `R06.pdf`)

`"..."` marks parts left out here for length. The real response contains all five roles with the full structure.

```json
{
  "filename": "R06.pdf",
  "candidate": {
    "name": "Vikram Menon",
    "sections_found": [
      "education",
      "experience",
      "skills",
      "summary"
    ],
    "education": [
      "B.E. in Computer Science & Engineering — Anna University | 2023"
    ],
    "degrees_detected": [
      "B.E"
    ],
    "experience": [
      {
        "title": "Cloud & DevOps Engineer — StratosGrid Technologies | Apr 2024 – Present",
        "details": [
          "Provisioned and managed production AWS workloads using Terraform and Kubernetes (EKS), maintaining 99.95% service uptime.",
          "..."
        ]
      },
      "..."
    ],
    "projects": [],
    "certifications": []
  },
  "skills": {
    "all": [
      "AWS",
      "Bash/Shell",
      "CI/CD",
      "Cloud Computing",
      "Deployment & Hosting",
      "Docker",
      "GitHub",
      "IAM",
      "Infrastructure as Code",
      "Kubernetes",
      "Linux",
      "Microservices",
      "Monitoring",
      "Networking",
      "Python",
      "Terraform"
    ],
    "technical_by_category": {
      "Cloud & DevOps": [
        "AWS",
        "CI/CD",
        "Cloud Computing",
        "Deployment & Hosting",
        "Docker",
        "Infrastructure as Code",
        "Kubernetes",
        "Linux",
        "Monitoring",
        "Networking",
        "Terraform"
      ]
    },
    "soft": []
  },
  "best_match": {
    "role_key": "cloud_engineer",
    "role_name": "Cloud Engineer",
    "overall_match_percent": 71.4,
    "match_level": "Strong match",
    "recommended": true,
    "message": "Best matching role: Cloud Engineer (71.4% - Strong match)."
  },
  "roles": [
    {
      "rank": 1,
      "role_key": "cloud_engineer",
      "role_name": "Cloud Engineer",
      "overall_match_percent": 71.4,
      "match_level": "Strong match",
      "required_skill_coverage_percent": 66.7,
      "preferred_skill_coverage_percent": 66.7,
      "text_similarity_raw_percent": 36.1,
      "text_similarity_score_percent": 90.3,
      "points": {
        "required_skills": 46.7,
        "text_similarity": 18.1,
        "preferred_skills": 6.7
      },
      "matched_required_skills": [
        {
          "requirement": "Cloud Computing",
          "options": [
            "Cloud Computing"
          ],
          "matched_with": "Cloud Computing",
          "match_type": "direct",
          "related_evidence": []
        },
        {
          "requirement": "AWS or Azure or Google Cloud Platform",
          "options": [
            "AWS",
            "Azure",
            "Google Cloud Platform"
          ],
          "matched_with": "AWS",
          "match_type": "direct",
          "related_evidence": []
        },
        "..."
      ],
      "missing_required_skills": [
        {
          "requirement": "System Administration",
          "options": [
            "System Administration"
          ],
          "matched_with": null,
          "match_type": null,
          "related_evidence": []
        },
        {
          "requirement": "Windows",
          "options": [
            "Windows"
          ],
          "matched_with": null,
          "match_type": null,
          "related_evidence": []
        },
        "..."
      ],
      "matched_preferred_skills": [
        {
          "requirement": "Kubernetes",
          "options": [
            "Kubernetes"
          ],
          "matched_with": "Kubernetes",
          "match_type": "direct",
          "related_evidence": []
        },
        "..."
      ],
      "missing_preferred_skills": [
        {
          "requirement": "Debugging",
          "options": [
            "Debugging"
          ],
          "matched_with": null,
          "match_type": null,
          "related_evidence": []
        }
      ],
      "top_matching_terms": [
        "cloud",
        "infrastructure",
        "devops",
        "aws",
        "..."
      ],
      "suggestions": [
        {
          "priority": "high",
          "type": "missing_required_skill",
          "skill": "System Administration",
          "message": "Missing required skill (System Administration): Set up and manage a Linux or Windows server in a virtual machine (users, services, backups)."
        },
        "..."
      ]
    },
    "... (4 more roles, same structure) ..."
  ],
  "scoring_method": "{ ... formula, weights, thresholds ... }",
  "warnings": [],
  "disclaimer": "Match percentages measure how closely the resume's content aligns with each job description, using TF-IDF cosine similarity and skill matching. They are NOT a probability of being hired. The method is similarity-based; no supervised or deep-learning model was trained."
}
```

Main fields: `candidate` (extracted information), `skills`, `best_match` (`recommended` is `false` when no role is strong enough),
`roles` (sorted best first; each has `rank`, `overall_match_percent`, the three component percentages, `points`, matched and
missing required/preferred skills, `top_matching_terms`, `suggestions`), `scoring_method`, `warnings`, `disclaimer`.
In a matched skill, `match_type` is `direct` (named in the resume) or `related` (implied by the tools in `related_evidence`).

### Settings (environment variables, optional)

| Variable | Default | Meaning |
|---|---|---|
| `RESUMEMATCH_CORS_ORIGINS` | `*` | comma-separated list of websites allowed to call the API from a browser. Use the frontend's address in production. |
| `RESUMEMATCH_MAX_UPLOAD_MB` | `10` | maximum upload size |

Example: `$env:RESUMEMATCH_CORS_ORIGINS = "http://localhost:5173"` before starting the server.

## 9. Changing the job descriptions or skills

- Job descriptions are plain text files in `dataset/job_descriptions/`, using the headings `Job Title:`, `Job Description:`,
  `Required Technical Skills:`, `Required Qualifications:`, `Required Experience:`, `Preferred Skills:`. Edit a file and restart the
  server. If a file is empty or missing, the API answers 503 and `GET /` shows the problem.
- A skill that is not in `skills_vocabulary.py` cannot be recognised. To add one, add a line to the `SKILLS` dictionary.

## 10. Evaluation

`EVALUATION_REPORT.md` and `evaluation_results.csv` contain the results for the 12 sample resumes (60 resume-role pairs), the
points breakdown, close calls, and the skill-extraction accuracy against a hand-written answer key.
Regenerate them with `python backend/evaluate_resumes.py`.

## 11. Running the tests

From the project root, with `(venv)` active:

```powershell
python backend/run_all_tests.py
```

This runs all eight test scripts and prints one summary table (about 15 seconds). You can also run them individually:

| Command | What it checks |
|---|---|
| `python backend/test_resume_parser.py` | PDF text extraction for all 12 resumes |
| `python backend/test_bad_pdfs.py` | 7 kinds of bad file are rejected (fake, empty, short, scanned-style, password, wrong extension, missing) |
| `python backend/test_batch1.py` | preprocessing, resume analysis, job description loading |
| `python backend/test_stage7_tfidf.py` | TF-IDF vectors, shared vocabulary, empty-text safety |
| `python backend/test_stage8_matcher.py` | cosine similarity, alternative skills, related evidence, no double counting |
| `python backend/test_stage9_recommendation.py` | scoring formula with hand-calculated examples, ranking, no forced recommendation |
| `python backend/test_api.py` | the HTTP API: success, every error code, temporary-file cleanup, CORS, Swagger, server faults |
| `python backend/test_stage12_evaluation.py` | all 12 resumes end to end, independent recomputation of scores, accuracy vs the answer key, repeatability |

Each script ends with an `ALL ... PASSED` line (or the number of failures) and exits with a non-zero code on failure.

## 12. Known limitations

- **OCR is not implemented.** Scanned or image-only PDFs are detected and rejected with a clear message; they are not read.
- Skill extraction is **dictionary matching**. Skills missing from the vocabulary (for example Airflow, Kafka, Snowflake, LangChain) are invisible.
- A **keyword is not proof of skill**: a passing mention earns the same credit as deep experience. On the 12 sample resumes
  the extractor made 8 false positives and 3 misses (precision 94.8%, recall 98.0%); see `EVALUATION_REPORT.md`. These figures are
  optimistic for new resumes because the vocabulary was refined while reading those same 12 resumes, and the answer key was
  written by a single annotator.
- Single-letter or ordinary-word skills (`R`, `Go`) are not detected.
- "Related evidence" (for example PyTorch counting for Deep Learning) is a judgement call; it is always labelled `related`.
- The similarity scaling (0.40) and the match thresholds are judgement-based and calibrated on only 12 resumes.
- Qualifications and years of experience are not scored.
- Roles outside the five (for example data analyst or data engineer) get low or uncertain scores by design.
- Only English resumes in text-based PDFs are supported. The job descriptions are fixed files, not uploaded by users.
- The API has no login or rate limiting; add them before exposing it publicly.

## 13. Possible future enhancements

- OCR for scanned PDFs (for example Tesseract), as an optional extra.
- A larger, reviewed skill vocabulary and a second annotator for the answer key; evaluate on more resumes.
- Detect years of experience and degree level reliably, then add them to the score.
- Support for more roles, or job descriptions uploaded by the user.
- Semantic embeddings for similarity (would need a new dependency and approval).
- A supervised model only if a large set of resumes labelled by real recruiters becomes available.
- Authentication, rate limiting and Docker packaging for deployment.
