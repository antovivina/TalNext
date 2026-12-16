"""
feature_extraction.py  (Stage 7)  -  TF-IDF feature extraction

WHAT IS TF-IDF?
    TF-IDF turns text into numbers so a computer can compare documents.
      TF  (term frequency)          : how often a word appears in a document.
      IDF (inverse document freq.)  : how RARE the word is across all documents.
    A word that appears in every job description (like "python" or "git") says little about
    which role fits, so it gets a low weight. A word that appears in only one job description
    (like "terraform" or "tensorflow") is a strong signal, so it gets a high weight.
    Each document becomes a vector: one number per word/phrase in the vocabulary.

HOW WE USE IT
    1. The vectorizer LEARNS the vocabulary and the IDF weights from the 5 job descriptions only
       (fit). This is not "training a model" - it is just counting words. There are no labels
       and nothing is predicted.
    2. The SAME fitted vectorizer then converts any resume into a vector (transform), so the
       resume and the job descriptions live in the same number space and can be compared.
       (Using separate vectorizers would give each document its own incompatible number space.)
    3. matcher.py compares the vectors with cosine similarity.
    Because the vocabulary comes from the job descriptions, resume words that never appear in
    any job description are ignored - they cannot affect the match.
"""

from sklearn.feature_extraction.text import TfidfVectorizer

from backend.text_preprocessing import preprocess_text


def build_job_document(job):
    """
    Build the text used to represent ONE job description.
    We use the meaningful lines (title, responsibilities, skills, qualifications, experience,
    preferred skills) and skip headings such as "Required Technical Skills:", which would be noise.
    The original job-description text is not modified.
    """
    pieces = [job.get("title", "")]
    pieces += job.get("responsibilities", [])
    pieces += job.get("required_skill_lines", [])
    pieces += job.get("qualifications", [])
    pieces += job.get("experience_requirements", [])
    pieces += job.get("preferred_lines", [])
    return "\n".join(piece for piece in pieces if piece)


class JobVectorizer:
    """
    Wraps scikit-learn's TfidfVectorizer so that one fitted vectorizer is shared by
    all five job descriptions and every resume.
    """

    def __init__(self):
        # Our text is ALREADY tokenized by text_preprocessing.py (it keeps C++, .NET, CI/CD ...),
        # so we tell scikit-learn to split only on spaces and not to lowercase/re-clean it.
        self.vectorizer = TfidfVectorizer(
            tokenizer=str.split,
            token_pattern=None,
            lowercase=False,
            ngram_range=(1, 2),   # single words AND two-word phrases ("machine learning", "rest apis")
            sublinear_tf=True,    # dampens very frequent words (log scaling)
        )
        self.role_keys = []
        self.job_matrix = None    # one row per job description
        self.is_fitted = False

    def fit(self, jobs):
        """Learn vocabulary + IDF from the job descriptions. `jobs` is {role_key: job_analysis}."""
        if not jobs:
            raise ValueError("No job descriptions were provided to build the TF-IDF vocabulary.")

        self.role_keys = list(jobs.keys())
        documents = [preprocess_text(build_job_document(jobs[key])) for key in self.role_keys]

        if not any(documents):
            raise ValueError("All job descriptions are empty after preprocessing.")

        self.job_matrix = self.vectorizer.fit_transform(documents)
        self.is_fitted = True
        return self

    def transform_resume(self, raw_resume_text):
        """
        Convert resume text into a TF-IDF vector with the SAME vocabulary as the jobs.
        Empty text gives an all-zero vector (similarity 0) instead of an error.
        """
        if not self.is_fitted:
            raise RuntimeError("JobVectorizer.fit() must be called before transform_resume().")

        processed = preprocess_text(raw_resume_text or "")
        return self.vectorizer.transform([processed])

    def top_shared_terms(self, resume_vector, role_key, how_many=8):
        """
        Explainability helper: which words/phrases contribute most to the similarity
        between this resume and this job? (product of the two TF-IDF weights)
        """
        row = self.role_keys.index(role_key)
        job_vector = self.job_matrix[row]
        contributions = resume_vector.multiply(job_vector).toarray().ravel()
        terms = self.vectorizer.get_feature_names_out()
        best = contributions.argsort()[::-1][:how_many]
        return [terms[i] for i in best if contributions[i] > 0]
