
const API_URL = "http://127.0.0.1:8000/analyze";

const resumeInput = document.getElementById("resumeInput");
const browseButton = document.getElementById("browseButton");
const dropZone = document.getElementById("dropZone");
const selectedFile = document.getElementById("selectedFile");
const fileName = document.getElementById("fileName");
const removeFile = document.getElementById("removeFile");
const analyzeButton = document.getElementById("analyzeButton");
const statusMessage = document.getElementById("statusMessage");
const loadingPanel = document.getElementById("loadingPanel");
const resultsSection = document.getElementById("resultsSection");

let selectedResume = null;

// ---------- FILE UPLOAD ----------

browseButton.addEventListener("click", () => resumeInput.click());

resumeInput.addEventListener("change", () => {
    if (resumeInput.files.length) {
        selectFile(resumeInput.files[0]);
    }
});

dropZone.addEventListener("dragover", event => {
    event.preventDefault();
    dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", () => {
    dropZone.classList.remove("drag-over");
});

dropZone.addEventListener("drop", event => {
    event.preventDefault();
    dropZone.classList.remove("drag-over");

    const file = event.dataTransfer.files[0];
    if (file) selectFile(file);
});

function selectFile(file) {
    clearStatus();

    if (!file.name.toLowerCase().endsWith(".pdf") ||
        (file.type && file.type !== "application/pdf")) {
        showStatus("Please select a valid PDF resume.");
        return;
    }

    if (file.size === 0) {
        showStatus("The selected file is empty.");
        return;
    }

    selectedResume = file;
    fileName.textContent = file.name;
    selectedFile.hidden = false;
    analyzeButton.disabled = false;
}

removeFile.addEventListener("click", () => {
    selectedResume = null;
    resumeInput.value = "";
    selectedFile.hidden = true;
    analyzeButton.disabled = true;
    clearStatus();
});

// ---------- ANALYZE RESUME ----------

analyzeButton.addEventListener("click", analyzeResume);

async function analyzeResume() {
    if (!selectedResume) {
        showStatus("Please select a PDF resume first.");
        return;
    }

    clearStatus();
    resultsSection.hidden = true;
    loadingPanel.hidden = false;
    analyzeButton.disabled = true;
    analyzeButton.textContent = "Analyzing...";

    try {
        const formData = new FormData();
        formData.append("file", selectedResume);

        const response = await fetch(API_URL, {
            method: "POST",
            body: formData
        });

        const rawText = await response.text();
        let data;

        try {
            data = JSON.parse(rawText);
        } catch {
            throw new Error("The server returned an unexpected response.");
        }

        if (!response.ok) {
            throw new Error(getErrorMessage(data, response.status));
        }

        if (!data || !data.candidate || !data.skills) {
            throw new Error("The API response is missing candidate or skills data.");
        }

        console.log("TalNext API response:", data);

        renderResults(data);

        loadingPanel.hidden = true;
        resultsSection.hidden = false;
        resultsSection.scrollIntoView({ behavior: "smooth" });

    } catch (error) {
        console.error("TalNext API error:", error);
        loadingPanel.hidden = true;

        showStatus(
            error.message.includes("Failed to fetch")
                ? "Cannot connect to the backend. Please start the FastAPI server and try again."
                : error.message
        );

    } finally {
        analyzeButton.disabled = !selectedResume;
        analyzeButton.innerHTML = 'Analyze my resume <span>→</span>';
    }
}

// ---------- HELPERS ----------

function getValue(object, keys) {
    if (!object || typeof object !== "object") return undefined;

    for (const key of keys) {
        if (object[key] !== undefined && object[key] !== null) {
            return object[key];
        }
    }

    return undefined;
}

function getErrorMessage(data, status) {
    if (typeof data.detail === "string") return data.detail;
    if (typeof data.message === "string") return data.message;

    if (Array.isArray(data.detail)) {
        return data.detail
            .map(item => item.msg || JSON.stringify(item))
            .join(", ");
    }

    return `Analysis failed (HTTP ${status}). Please try again.`;
}

function safeText(value, fallback = "Not available") {
    if (value === undefined || value === null || value === "") {
        return fallback;
    }

    if (typeof value === "object") return fallback;

    return String(value);
}

function getScore(item) {
    let score = getValue(item, [
        "overall_match_percent",
        "score",
        "match_score",
        "percentage",
        "match_percentage"
    ]);

    if (typeof score === "string") {
        score = parseFloat(score.replace("%", ""));
    }

    if (typeof score !== "number" || !Number.isFinite(score)) {
        return null;
    }

    if (score >= 0 && score <= 1) {
        score *= 100;
    }

    return Math.max(0, Math.min(100, score));
}

function getRole(item) {
    if (typeof item === "string") return item;

    return safeText(getValue(item, [
        "role_name",
        "job_role",
        "role",
        "job_title",
        "title",
        "position",
        "name"
    ]), "Job role");
}

function getMatches(data) {
    return Array.isArray(data.roles) ? data.roles : [];
}

function getSkills(data) {
    return Array.isArray(data.skills?.all) ? data.skills.all : [];
}

function createElement(tag, className = "", content) {
    const element = document.createElement(tag);

    if (className) element.className = className;

    if (content !== undefined) {
        element.textContent = content;
    }

    return element;
}

// ---------- DISPLAY RESULTS ----------

function renderResults(data) {
    const candidate = data.candidate || {};
    const skills = data.skills || {};
    const matches = getMatches(data);
    const bestMatch = data.best_match || null;

    // Candidate profile
    document.getElementById("candidateName").textContent =
        safeText(candidate.name, "Resume analysis");

    document.getElementById("candidateSummary").textContent =
        safeText(candidate.summary, "Your resume has been analyzed.");

    // Skills
    const allSkills = getSkills(data);

    document.getElementById("skillCount").textContent =
        allSkills.length;

    renderSkillCategories(skills);

    // Best career match
    const bestRole = bestMatch || matches[0] || null;

    if (bestRole) {
        const score = getScore(bestRole);

        document.getElementById("bestRole").textContent =
            getRole(bestRole);

        document.getElementById("bestScore").textContent =
            score === null ? "—" : `${score.toFixed(1)}%`;

        document.getElementById("bestProgress").style.width =
            `${score ?? 0}%`;

    } else {
        document.getElementById("bestRole").textContent =
            "No recommended match";

        document.getElementById("bestScore").textContent = "—";
        document.getElementById("bestProgress").style.width = "0%";
    }

    // All career opportunities
    renderMatches(matches, bestRole);

    // IMPORTANT: Get detailed role data from data.roles
    const topRole = matches.find(role =>
        bestMatch && role.role_key === bestMatch.role_key
    ) || matches[0] || null;

    console.log("Detailed best role:", topRole);

    // Growth areas: missing skills
    const missingRequired = topRole?.missing_required_skills || [];
    const missingPreferred = topRole?.missing_preferred_skills || [];

    const missingSkills = [
        ...missingRequired,
        ...missingPreferred
    ];

    console.log("Missing skills:", missingSkills);

    renderSkillList("missingSkillsList", missingSkills);

    // Next steps: improvement suggestions
    const suggestions = topRole?.suggestions || [];

    console.log("Improvement suggestions:", suggestions);

    renderSuggestions(suggestions);
}

// ---------- SKILL CATEGORIES ----------

function renderSkillCategories(skills) {
    const container = document.getElementById("skillsList");
    container.replaceChildren();

    const categories = skills.technical_by_category || {};
    const softSkills = Array.isArray(skills.soft) ? skills.soft : [];

    let hasContent = false;

    Object.entries(categories).forEach(([category, items]) => {
        if (!Array.isArray(items) || items.length === 0) return;

        hasContent = true;

        container.appendChild(
            createElement("h4", "skill-category-title", category)
        );

        const chipContainer = createElement("div", "skill-category-items");

        items.forEach(skill => {
            chipContainer.appendChild(
                createElement("span", "skill-chip", skill)
            );
        });

        container.appendChild(chipContainer);
    });

    if (softSkills.length > 0) {
        hasContent = true;

        container.appendChild(
            createElement("h4", "skill-category-title", "Soft Skills")
        );

        const chipContainer = createElement("div", "skill-category-items");

        softSkills.forEach(skill => {
            chipContainer.appendChild(
                createElement("span", "skill-chip", skill)
            );
        });

        container.appendChild(chipContainer);
    }

    if (!hasContent) {
        renderSkillList("skillsList", getSkills({ skills }));
    }
}

// ---------- CAREER MATCHES ----------

function renderMatches(matches, bestRole) {
    const container = document.getElementById("matchList");
    container.replaceChildren();

    if (!matches.length) {
        container.textContent = "No career matches were returned by the API.";
        return;
    }

    const sorted = [...matches].sort(
        (a, b) => (getScore(b) ?? -1) - (getScore(a) ?? -1)
    );

    sorted.forEach(item => {
        const score = getScore(item);

        const isBest = bestRole &&
            item.role_key === bestRole.role_key;

        const row = createElement(
            "div",
            `match-row${isBest ? " best" : ""}`
        );

        const roleName = createElement(
            "div",
            "match-role",
            getRole(item)
        );

        const track = createElement("div", "match-track");
        const fill = createElement("span", "match-fill");

        fill.style.width = `${score ?? 0}%`;
        track.appendChild(fill);

        const scoreLabel = createElement(
            "div",
            "match-score",
            score === null ? "—" : `${score.toFixed(1)}%`
        );

        const level = createElement(
            "div",
            "match-level",
            safeText(item.match_level, "")
        );

        row.append(roleName, track, scoreLabel, level);
        container.appendChild(row);
    });
}

// ---------- SKILL LIST ----------

function renderSkillList(elementId, skills) {
    const container = document.getElementById(elementId);
    container.replaceChildren();

    if (!Array.isArray(skills) || skills.length === 0) {
        container.appendChild(
            createElement("p", "muted", "No information available.")
        );
        return;
    }

    skills.forEach(skill => {
        let label = "";

        if (typeof skill === "string") {
            label = skill;
        } else {
            label = safeText(
                getValue(skill, ["requirement", "skill", "name"]),
                ""
            );
        }

        if (label) {
            container.appendChild(
                createElement("span", "skill-chip", label)
            );
        }
    });
}

// ---------- SUGGESTIONS ----------

function renderSuggestions(suggestions) {
    const container = document.getElementById("suggestionsList");
    container.replaceChildren();

    if (!Array.isArray(suggestions) || suggestions.length === 0) {
        container.appendChild(
            createElement(
                "li",
                "",
                "No improvement suggestions were returned."
            )
        );
        return;
    }

    suggestions.forEach(suggestion => {
        const item = createElement("li");

        if (typeof suggestion === "string") {
            item.textContent = suggestion;
        } else {
            const message = safeText(
                getValue(suggestion, [
                    "message",
                    "suggestion",
                    "description",
                    "text"
                ]),
                ""
            );

            const priority = safeText(suggestion.priority, "");

            if (priority) {
                item.appendChild(
                    createElement(
                        "strong",
                        "suggestion-priority",
                        `${priority.toUpperCase()}: `
                    )
                );
            }

            item.appendChild(document.createTextNode(message));
        }

        container.appendChild(item);
    });
}

// ---------- RESET / STATUS ----------

document.getElementById("analyzeAnother").addEventListener("click", () => {
    selectedResume = null;
    resumeInput.value = "";
    selectedFile.hidden = true;
    resultsSection.hidden = true;
    analyzeButton.disabled = true;

    clearStatus();

    document.getElementById("bestProgress").style.width = "0%";
    document.getElementById("bestRole").textContent = "—";
    document.getElementById("bestScore").textContent = "—";

    document.getElementById("analyzer").scrollIntoView({
        behavior: "smooth"
    });
});

function showStatus(message) {
    statusMessage.textContent = message;
}

function clearStatus() {
    statusMessage.textContent = "";
}
