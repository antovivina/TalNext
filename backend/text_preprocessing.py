"""
text_preprocessing.py  (Stage 4)

Turns raw resume / job-description text into clean tokens that machine learning can use.

Pipeline:   raw text -> clean_text -> tokenize -> remove_stop_words -> normalize -> tokens

IMPORTANT: this module never changes the raw text. It returns NEW text/tokens, so the
original extracted resume text is always kept separately.
"""

import re
import unicodedata

# ---------------------------------------------------------------------------
# 1. Stop words (very common words such as "the", "and", "with")
# ---------------------------------------------------------------------------
_STOP_WORDS_CACHE = None
STOP_WORDS_SOURCE = "not loaded yet"

# Resume-specific filler that carries no meaning for matching
EXTRA_STOP_WORDS = {"email", "phone", "linkedin", "github", "com", "www", "http", "https"}


def load_stop_words():
    """Load English stop words from NLTK. Falls back to scikit-learn's list if NLTK data is missing."""
    global _STOP_WORDS_CACHE, STOP_WORDS_SOURCE
    if _STOP_WORDS_CACHE is not None:
        return _STOP_WORDS_CACHE

    words = None
    try:
        from nltk.corpus import stopwords
        try:
            words = set(stopwords.words("english"))
        except LookupError:
            import nltk
            nltk.download("stopwords", quiet=True)  # one-time download (needs internet)
            words = set(stopwords.words("english"))
        STOP_WORDS_SOURCE = "NLTK"
    except Exception:
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
        words = set(ENGLISH_STOP_WORDS)
        STOP_WORDS_SOURCE = "scikit-learn (fallback, NLTK data not available)"

    _STOP_WORDS_CACHE = words | EXTRA_STOP_WORDS
    return _STOP_WORDS_CACHE


# ---------------------------------------------------------------------------
# 2. Cleaning
# ---------------------------------------------------------------------------
URL_PATTERN = re.compile(r"(https?://\S+|www\.\S+|\b(?:linkedin|github)\.com/\S*)", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"\S+@\S+\.\S+")
PHONE_PATTERN = re.compile(r"\+?\d[\d\s\-()]{8,}\d")
# Keep letters, digits and the symbols that matter in tech terms: + # . / -
UNWANTED_CHARS = re.compile(r"[^a-z0-9+#./\-\s]")


def clean_text(raw_text):
    """
    Return a cleaned, lowercase version of the text.
    Removes URLs, emails, phone numbers, bullets and other noise, but keeps
    technical symbols so that C++, C#, .NET, Node.js and CI/CD survive.
    """
    text = unicodedata.normalize("NFKC", raw_text)

    # Replace fancy dashes and quotes with simple ones
    text = text.replace("\u2013", " ").replace("\u2014", " ")   # en dash, em dash
    text = text.replace("\u2018", "'").replace("\u2019", "'")

    text = URL_PATTERN.sub(" ", text)
    text = EMAIL_PATTERN.sub(" ", text)
    text = PHONE_PATTERN.sub(" ", text)

    text = text.lower()
    text = text.replace("&", " and ")
    text = UNWANTED_CHARS.sub(" ", text)     # bullets, pipes, brackets, commas ...
    text = re.sub(r"\s+", " ", text).strip()  # collapse all whitespace
    return text


# ---------------------------------------------------------------------------
# 3. Tokenization (splitting text into words)
# ---------------------------------------------------------------------------
# Order matters: special technical terms are tried first.
TOKEN_PATTERN = re.compile(
    r"scikit-learn"                # keeps the hyphen
    r"|c\+\+|c#|f#"                # C++, C#, F#
    r"|\.net"                      # .NET
    r"|ci/cd"                      # CI/CD
    r"|[a-z0-9]+(?:\.[a-z0-9]+)*"  # normal words, plus node.js, vue.js, asp.net
)


def tokenize(clean):
    """Split cleaned text into a list of tokens."""
    return TOKEN_PATTERN.findall(clean)


# ---------------------------------------------------------------------------
# 4. Stop-word / noise removal
# ---------------------------------------------------------------------------
KEEP_SHORT_TOKENS = {"c", "r"}   # one-letter programming languages


def remove_stop_words(tokens):
    """Remove stop words, pure numbers and one-letter noise."""
    stop_words = load_stop_words()
    kept = []
    for token in tokens:
        if token in stop_words:
            continue
        if token.isdigit():
            continue
        if len(token) == 1 and token not in KEEP_SHORT_TOKENS:
            continue
        kept.append(token)
    return kept


# ---------------------------------------------------------------------------
# 5. Normalization (writing the same thing the same way)
# ---------------------------------------------------------------------------
# We deliberately do NOT use stemming/lemmatization: it would damage technical words
# (for example "pandas" -> "panda", "kubernetes" -> "kubernet").
TOKEN_ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "k8s": "kubernetes",
    "sklearn": "scikit-learn",
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "node.js",
    "golang": "go",
    "postgres": "postgresql",
    "html5": "html",
    "css3": "css",
    "cpp": "c++",
    "llms": "llm",
}


def normalize_tokens(tokens):
    """Map spelling variants to one standard form."""
    return [TOKEN_ALIASES.get(token, token) for token in tokens]


# ---------------------------------------------------------------------------
# 6. Main entry points
# ---------------------------------------------------------------------------
def preprocess_tokens(raw_text):
    """Raw text -> list of clean tokens."""
    clean = clean_text(raw_text)
    tokens = tokenize(clean)
    tokens = remove_stop_words(tokens)
    return normalize_tokens(tokens)


def preprocess_text(raw_text):
    """Raw text -> one clean string (tokens joined by spaces). This is what TF-IDF will use in Stage 7."""
    return " ".join(preprocess_tokens(raw_text))
