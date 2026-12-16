"""
evaluation_gold.py  (Stage 12)  -  a HAND-WRITTEN answer key for the 12 sample resumes.

For every resume, GOLD_PRESENT lists the skills (from our skill vocabulary) that a human reader
would say the resume clearly demonstrates. It was written by reading each PDF, NOT by looking at
what the program extracted, so it can be used to measure the extractor honestly.

IMPORTANT HONESTY NOTES
  * The labels were written by one annotator (the developer assistant). A second person
    should review them. Borderline cases are listed in KNOWN_FALSE_POSITIVES / KNOWN_MISSES.
  * KNOWN_FALSE_POSITIVES: skills the extractor reports although the resume does not really show them.
  * KNOWN_MISSES: skills the resume shows but the extractor cannot find (vocabulary/phrasing limits).
  * These two lists are NOT used to hide problems: the Stage 12 test fails if the extractor's
    mistakes ever differ from these lists (so a regression, or an improvement, is noticed),
    and the evaluation report counts every one of them against the extractor.
"""

GOLD_PRESENT = {
    "R01": ["Python", "Java", "C", "C++", "R", "SQL", "JavaScript", "HTML", "CSS", "React", "Node.js", "Flask",
            "FastAPI", "PostgreSQL", "Docker", "Git", "GitHub", "Google Cloud Platform", "REST APIs", "Pandas",
            "NumPy", "Matplotlib", "Redis", "CI/CD", "Software Testing", "Authentication"],
    "R02": ["Python", "TypeScript", "JavaScript", "React", "Next.js", "FastAPI", "SQL", "PostgreSQL", "LLMs", "RAG",
            "Git", "GitHub", "Docker", "AWS", "Tailwind CSS", "CSS", "REST APIs", "Cloud Computing", "Deployment & Hosting"],
    "R03": ["SQL", "PostgreSQL", "Python", "Pandas", "NumPy", "Data Visualization", "Data Preprocessing"],
    "R04": [],
    "R05": [],
    "R06": ["AWS", "Terraform", "Kubernetes", "Docker", "GitHub", "Linux", "Monitoring", "Python", "Bash/Shell", "CI/CD",
            "IAM", "Infrastructure as Code", "Microservices", "Networking", "Cloud Computing", "Deployment & Hosting",
            "System Administration"],
    "R07": ["Python", "PyTorch", "Scikit-learn", "FastAPI", "Docker", "AWS", "RAG", "LLMs", "Generative AI",
            "Machine Learning", "Feature Engineering", "Deployment & Hosting"],
    "R08": ["SIEM", "Burp Suite", "OWASP", "Vulnerability Assessment", "Incident Response", "Python", "AWS", "Azure",
            "Cybersecurity", "SOC", "Threat Analysis", "Security Compliance", "Penetration Testing"],
    "R09": ["Java", "Go", "Spring Boot", "Python", "PostgreSQL", "Redis", "Microservices", "Docker", "Git", "System Design",
            "REST APIs", "Authentication", "CI/CD", "Software Testing"],
    "R10": ["SQL", "Python", "Spark", "AWS", "Git", "CI/CD"],
    "R11": ["React", "Next.js", "TypeScript", "JavaScript", "HTML", "CSS", "Tailwind CSS", "React Native", "Redux",
            "GraphQL", "REST APIs", "WebSockets", "Software Testing", "Vite", "Webpack", "UI/UX Design", "GitHub"],
    "R12": ["Python", "Java", "TypeScript", "SQL", "REST APIs", "GraphQL", "Postman", "Docker", "GitHub", "Jenkins", "CI/CD",
            "Software Testing", "Microservices", "Redis", "LLMs", "RAG", "Attention to Detail"],
}

# Reported by the extractor but NOT really demonstrated (with the reason).
KNOWN_FALSE_POSITIVES = {
    "R01": {"Research": "'Research Assistant' is a job title, not a stated skill",
            "Teamwork": "matched the word 'collaboration' in 'GitHub collaboration'"},
    "R03": {"Mathematics": "matched the degree name 'B.Sc. in Mathematics'",
            "Analytical Thinking": "matched 'Analytical' inside the job title 'Analytical Data & BI Analyst'"},
    "R08": {"Monitoring": "matched the phrase 'security posture monitoring' (generic word, not a tool)"},
    "R10": {"Machine Learning": "matched 'ML' in 'Partnered with ML and BI teams' (works WITH ML teams, does no ML)"},
    "R11": {"Deployment & Hosting": "matched 'Vercel' in 'Vercel AI SDK' (an AI library, not hosting)"},
    "R12": {"Deployment & Hosting": "matched 'staging deployment' in a testing sentence"},
}

# Demonstrated by the resume but NOT found by the extractor (with the reason).
KNOWN_MISSES = {
    "R01": {"R": "single-letter language 'R' is not matched (too ambiguous)"},
    "R06": {"System Administration": "'Managed Linux server hardening' is not a vocabulary phrase"},
    "R09": {"Go": "'Go' is an ordinary English word, so it is not matched on its own"},
}
