"""
skills_vocabulary.py  (NEW FILE - Stage 5)

A hand-written dictionary of skills the system knows about.

Each entry looks like:
    "Canonical Name": ("Category", ["alias 1", "alias 2", ...])

- The canonical name is the single official spelling we report (e.g. "JavaScript").
- Aliases are other ways people write the same skill (e.g. "js", "ecmascript").
- The canonical name itself is always matched too, so you don't need to repeat it.

You can add new skills here at any time. No other file needs to change.
Both resumes AND job descriptions use this same vocabulary, so skills are
compared fairly ("JS" in a resume equals "JavaScript" in a job description).
"""

SOFT_SKILLS_CATEGORY = "Soft Skills"

SKILLS = {
    # ---------------- Programming languages ----------------
    "Python": ("Programming Languages", ["python3", "python 3"]),
    "Java": ("Programming Languages", []),
    "JavaScript": ("Programming Languages", ["js", "ecmascript", "es6"]),
    "TypeScript": ("Programming Languages", ["ts"]),
    "C++": ("Programming Languages", ["cpp"]),
    "C#": ("Programming Languages", ["csharp"]),
    "Go": ("Programming Languages", ["golang"]),
    "Rust": ("Programming Languages", []),
    "PHP": ("Programming Languages", []),
    "Kotlin": ("Programming Languages", []),
    "Swift": ("Programming Languages", []),
    "Ruby": ("Programming Languages", []),
    "Scala": ("Programming Languages", []),
    "Dart": ("Programming Languages", []),
    "MATLAB": ("Programming Languages", []),
    "R": ("Programming Languages", ["r programming", "r language"]),
    "SQL": ("Programming Languages", ["t-sql", "pl/sql"]),
    "Bash/Shell": ("Programming Languages", ["bash", "shell scripting", "shell script", "powershell"]),

    # ---------------- Web / frontend ----------------
    "HTML": ("Web Development", ["html5"]),
    "CSS": ("Web Development", ["css3"]),
    "React": ("Web Development", ["react.js", "reactjs"]),
    "Next.js": ("Web Development", ["nextjs"]),
    "Angular": ("Web Development", ["angularjs"]),
    "Vue.js": ("Web Development", ["vue", "vuejs"]),
    "React Native": ("Web Development", []),
    "Flutter": ("Web Development", []),
    "Tailwind CSS": ("Web Development", ["tailwind"]),
    "Bootstrap": ("Web Development", []),
    "Redux": ("Web Development", ["redux toolkit"]),
    "jQuery": ("Web Development", []),
    "Webpack": ("Web Development", []),
    "Vite": ("Web Development", []),
    "UI/UX Design": ("Web Development", ["ui design", "ux design", "user interface design", "wireframing", "figma", "prototyping"]),
    "Responsive Design": ("Web Development", ["responsive web design", "responsive ui"]),

    # ---------------- Backend / APIs ----------------
    "Node.js": ("Backend & APIs", ["nodejs"]),
    "Express.js": ("Backend & APIs", ["expressjs", "express js"]),
    "Django": ("Backend & APIs", []),
    "Flask": ("Backend & APIs", []),
    "FastAPI": ("Backend & APIs", []),
    "Spring Boot": ("Backend & APIs", ["spring framework"]),
    ".NET": ("Backend & APIs", ["asp.net", "dotnet"]),
    "REST APIs": ("Backend & APIs", ["rest api", "restful", "restful api", "restful apis"]),
    "GraphQL": ("Backend & APIs", []),
    "Microservices": ("Backend & APIs", ["microservice"]),
    "WebSockets": ("Backend & APIs", ["websocket"]),
    "Authentication": ("Backend & APIs", ["oauth", "jwt", "authentication and authorization"]),

    # ---------------- Databases ----------------
    "PostgreSQL": ("Databases", ["postgres"]),
    "MySQL": ("Databases", []),
    "MongoDB": ("Databases", ["mongo"]),
    "SQLite": ("Databases", []),
    "Redis": ("Databases", []),
    "NoSQL": ("Databases", []),
    "Firebase": ("Databases", []),
    "Database Design": ("Databases", ["database management", "dbms", "database schema design"]),

    # ---------------- Cloud & DevOps ----------------
    "AWS": ("Cloud & DevOps", ["amazon web services", "ec2", "s3"]),
    "Azure": ("Cloud & DevOps", ["microsoft azure"]),
    "Google Cloud Platform": ("Cloud & DevOps", ["gcp", "google cloud"]),
    "Docker": ("Cloud & DevOps", ["containerization", "containers"]),
    "Kubernetes": ("Cloud & DevOps", ["k8s"]),
    "Terraform": ("Cloud & DevOps", []),
    "Ansible": ("Cloud & DevOps", []),
    "Jenkins": ("Cloud & DevOps", []),
    "CI/CD": ("Cloud & DevOps", ["ci cd", "cicd", "continuous integration", "continuous delivery", "continuous deployment", "github actions", "gitlab ci", "ci pipeline", "ci pipelines"]),
    "Infrastructure as Code": ("Cloud & DevOps", ["iac"]),
    "Cloud Computing": ("Cloud & DevOps", ["cloud deployment", "cloud infrastructure", "cloud services", "cloud platforms"]),
    "Serverless": ("Cloud & DevOps", ["aws lambda", "lambda functions"]),
    "Linux": ("Cloud & DevOps", ["unix"]),
    "Monitoring": ("Cloud & DevOps", ["prometheus", "grafana", "cloudwatch", "observability"]),
    "Networking": ("Cloud & DevOps", ["computer networks", "computer networking", "network protocols", "tcp/ip", "dns", "vpc", "vpcs", "subnets", "subnetting"]),
    "Nginx": ("Cloud & DevOps", []),
    "Virtualization": ("Cloud & DevOps", ["virtual machines", "vmware", "virtualbox", "hypervisor", "kvm"]),
    "System Administration": ("Cloud & DevOps", ["sysadmin", "server administration", "linux administration", "windows administration"]),
    "Windows": ("Cloud & DevOps", ["windows server"]),
    "Deployment & Hosting": ("Cloud & DevOps", ["deployment", "deployed", "deploying", "hosting", "hosted", "web hosting", "vercel", "netlify", "heroku"]),

    # ---------------- AI / ML / Data ----------------
    "Machine Learning": ("AI / ML & Data", ["ml", "machine learning algorithms"]),
    "Deep Learning": ("AI / ML & Data", ["neural networks", "cnn", "rnn", "lstm"]),
    "NLP": ("AI / ML & Data", ["natural language processing"]),
    "Computer Vision": ("AI / ML & Data", ["opencv", "image processing", "object detection"]),
    "TensorFlow": ("AI / ML & Data", ["tensorflow lite"]),
    "PyTorch": ("AI / ML & Data", []),
    "Keras": ("AI / ML & Data", []),
    "Scikit-learn": ("AI / ML & Data", ["sklearn", "scikit learn"]),
    "NumPy": ("AI / ML & Data", []),
    "Pandas": ("AI / ML & Data", []),
    "Matplotlib": ("AI / ML & Data", []),
    "Seaborn": ("AI / ML & Data", []),
    "Data Visualization": ("AI / ML & Data", ["data visualisation", "visualization", "visualisation", "tableau", "power bi"]),
    "Data Preprocessing": ("AI / ML & Data", ["data cleaning", "data preparation", "data wrangling", "data preprocessing"]),
    "Feature Engineering": ("AI / ML & Data", []),
    "Data Analysis": ("AI / ML & Data", ["data analytics", "exploratory data analysis", "eda"]),
    "Statistics": ("AI / ML & Data", ["statistical analysis", "statistical"]),
    "Probability": ("AI / ML & Data", []),
    "Linear Algebra": ("AI / ML & Data", []),
    "Generative AI": ("AI / ML & Data", ["genai", "gen ai", "generative ai"]),
    "LLMs": ("AI / ML & Data", ["llm", "large language model", "large language models", "llm apis", "openai api", "gpt", "chatgpt"]),
    "Prompt Engineering": ("AI / ML & Data", ["prompt design"]),
    "RAG": ("AI / ML & Data", ["retrieval-augmented generation", "retrieval augmented generation", "vector search", "vector database"]),
    "MLOps": ("AI / ML & Data", ["ml ops"]),
    "Model Deployment": ("AI / ML & Data", ["deploying models", "deploy models", "model serving", "model deployment"]),
    "Hugging Face": ("AI / ML & Data", ["huggingface", "transformers"]),
    "Jupyter": ("AI / ML & Data", ["jupyter notebook", "google colab", "colab"]),
    "Spark": ("AI / ML & Data", ["pyspark", "apache spark"]),
    "Mathematics": ("AI / ML & Data", ["mathematical", "math"]),

    # ---------------- Cybersecurity ----------------
    "Cybersecurity": ("Cybersecurity", ["cyber security", "information security", "infosec"]),
    "Network Security": ("Cybersecurity", []),
    "Penetration Testing": ("Cybersecurity", ["pen testing", "pentesting", "pentest", "penetration tests", "penetration test", "pen tests", "pen test"]),
    "Ethical Hacking": ("Cybersecurity", []),
    "Vulnerability Assessment": ("Cybersecurity", ["vulnerability scanning", "vulnerability management", "vapt"]),
    "OWASP": ("Cybersecurity", ["owasp top 10"]),
    "SIEM": ("Cybersecurity", ["splunk", "qradar", "security information and event management"]),
    "Wireshark": ("Cybersecurity", []),
    "Nmap": ("Cybersecurity", []),
    "Metasploit": ("Cybersecurity", []),
    "Burp Suite": ("Cybersecurity", ["burpsuite"]),
    "Kali Linux": ("Cybersecurity", ["kali"]),
    "Cryptography": ("Cybersecurity", ["encryption"]),
    "Incident Response": ("Cybersecurity", ["incident handling"]),
    "Threat Analysis": ("Cybersecurity", ["threat detection", "threat hunting", "threat intelligence", "threat modeling", "threat modelling"]),
    "Firewalls": ("Cybersecurity", ["firewall", "ids/ips", "intrusion detection"]),
    "IAM": ("Cybersecurity", ["identity and access management", "access control"]),
    "SOC": ("Cybersecurity", ["security operations center", "security operations centre"]),
    "Malware Analysis": ("Cybersecurity", ["reverse engineering"]),
    "VPN": ("Cybersecurity", ["vpns", "virtual private network", "virtual private networks"]),
    "Security Monitoring": ("Cybersecurity", ["log monitoring", "snort", "suricata", "wazuh"]),
    "Application Security": ("Cybersecurity", ["app security", "secure coding", "web security", "web application security"]),
    "Risk Assessment": ("Cybersecurity", ["risk management"]),
    "Security Compliance": ("Cybersecurity", ["iso 27001", "nist", "soc 2", "gdpr", "compliance"]),

    # ---------------- Software engineering practices & tools ----------------
    "Git": ("Software Engineering", ["version control"]),
    "GitHub": ("Software Engineering", []),
    "GitLab": ("Software Engineering", []),
    "Data Structures & Algorithms": ("Software Engineering", ["data structures and algorithms", "data structures", "dsa"]),
    "OOP": ("Software Engineering", ["object-oriented programming", "object oriented programming", "object oriented"]),
    "Design Patterns": ("Software Engineering", []),
    "System Design": ("Software Engineering", ["software architecture"]),
    "Software Testing": ("Software Engineering", ["unit testing", "unit tests", "integration testing", "integration tests", "automated testing", "test automation", "qa automation", "jest", "junit", "selenium", "playwright", "pytest"]),
    "Agile": ("Software Engineering", ["scrum", "kanban"]),
    "SDLC": ("Software Engineering", ["software development life cycle", "software development lifecycle"]),
    "Debugging": ("Software Engineering", ["troubleshooting"]),
    "Code Review": ("Software Engineering", ["code reviews"]),
    "Postman": ("Software Engineering", ["api testing"]),

    # ---------------- Soft skills ----------------
    "Communication": (SOFT_SKILLS_CATEGORY, ["communication skills", "presentation skills", "verbal communication", "written communication"]),
    "Teamwork": (SOFT_SKILLS_CATEGORY, ["team work", "team player", "collaboration", "collaborative"]),
    "Problem Solving": (SOFT_SKILLS_CATEGORY, []),
    "Analytical Thinking": (SOFT_SKILLS_CATEGORY, ["analytical skills", "analytical"]),
    "Leadership": (SOFT_SKILLS_CATEGORY, ["team lead", "led a team"]),
    "Critical Thinking": (SOFT_SKILLS_CATEGORY, []),
    "Time Management": (SOFT_SKILLS_CATEGORY, []),
    "Adaptability": (SOFT_SKILLS_CATEGORY, ["adaptable", "continuous learning", "quick learner", "fast learner"]),
    "Attention to Detail": (SOFT_SKILLS_CATEGORY, ["detail-oriented", "detail oriented"]),
    "Research": (SOFT_SKILLS_CATEGORY, ["experimentation"]),
}

# Skills that are a single letter need extra care. We match them ONLY in their exact
# written case, and only when they stand alone (e.g. "Java, C, C++" but not "Section C.")
CASE_SENSITIVE_SKILLS = {
    "C": "Programming Languages",
}

# Short acronyms that are only safe to match in CAPITALS (case-sensitive).
# Example: "REST & gRPC APIs" counts as REST APIs, but the ordinary word "rest" does not.
CASE_SENSITIVE_ALIASES = {
    "REST APIs": ["REST"],
}

# For these skills the plain name is a normal English word or a single letter,
# so we do NOT match the name by itself; only the listed aliases are used.
NO_CANONICAL_MATCH = {"Go", "R"}

# ---------------------------------------------------------------------------
# OVERLAP RULES  (fixes false matches)
# "X": ["Y", ...] means: if the text matched X only INSIDE a longer phrase that matched
# one of the Y skills, ignore X.
# Example: the alias "js" appears inside "Node.js", but knowing Node.js does not
# automatically mean the resume says JavaScript.
# ---------------------------------------------------------------------------
OVERLAP_RULES = {
    "JavaScript": ["Node.js", "Next.js", "Vue.js", "Express.js", "React"],
    "Monitoring": ["Security Monitoring"],
    "Deployment & Hosting": ["Cloud Computing", "Model Deployment", "CI/CD"],
}

# ---------------------------------------------------------------------------
# RELATED EVIDENCE  (used only in matching, Stage 8)
# A general concept is also accepted when the resume names a specific tool for it.
# Example: a job asks for "Deep Learning"; a resume that lists PyTorch gets credit.
# These matches are always reported as "related evidence" so they stay transparent.
# Keep this list conservative. Edit it freely.
# ---------------------------------------------------------------------------
RELATED_EVIDENCE = {
    "SQL": ["PostgreSQL", "MySQL", "SQLite"],   # these ARE SQL databases
    "Database Design": ["SQL", "PostgreSQL", "MySQL", "MongoDB", "SQLite", "NoSQL"],
    "Cloud Computing": ["AWS", "Azure", "Google Cloud Platform", "Serverless"],
    "Deployment & Hosting": ["AWS", "Azure", "Google Cloud Platform", "Docker", "Kubernetes", "Serverless"],
    "Machine Learning": ["Scikit-learn", "TensorFlow", "PyTorch", "Keras"],
    "Deep Learning": ["TensorFlow", "PyTorch", "Keras"],
    "Data Preprocessing": ["Pandas"],
    "Data Visualization": ["Matplotlib", "Seaborn"],
    "Generative AI": ["LLMs", "Prompt Engineering", "RAG", "Hugging Face"],
    "LLMs": ["Generative AI", "RAG", "Hugging Face"],
    "Infrastructure as Code": ["Terraform", "Ansible"],
    "CI/CD": ["Jenkins"],
    "Git": ["GitHub", "GitLab"],
    "Docker": ["Kubernetes"],
    "Linux": ["Kali Linux"],
    "Networking": ["Wireshark", "Nmap"],
    "Ethical Hacking": ["Penetration Testing", "Metasploit", "Burp Suite", "Kali Linux"],
    "Vulnerability Assessment": ["Penetration Testing", "Nmap", "OWASP"],
    "Security Monitoring": ["SIEM"],
    "REST APIs": ["FastAPI", "Flask", "Django", "Express.js", "Spring Boot"],
    "Responsive Design": ["Tailwind CSS", "Bootstrap"],
}
