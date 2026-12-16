"""
schemas.py  (Stage 10)  -  the JSON shape of the API response.

These Pydantic models do two jobs:
  1. FastAPI validates every response against them, so the output format is always consistent.
  2. They generate the documentation shown in Swagger (/docs), which your frontend developer can read.
"""

from typing import Dict, List, Optional

from pydantic import BaseModel


class SkillResult(BaseModel):
    requirement: str                 # e.g. "Next.js or React"
    options: List[str]               # the alternatives that would satisfy it
    matched_with: Optional[str] = None
    match_type: Optional[str] = None  # "direct", "related" or null when missing
    related_evidence: List[str] = []  # tools that implied the skill (only for "related")


class Suggestion(BaseModel):
    priority: str                    # "high", "medium" or "low"
    type: str
    skill: str
    message: str


class ScorePoints(BaseModel):
    required_skills: float
    text_similarity: float
    preferred_skills: float


class RoleResult(BaseModel):
    rank: int
    role_key: str
    role_name: str
    overall_match_percent: float
    match_level: str
    required_skill_coverage_percent: float
    preferred_skill_coverage_percent: float
    text_similarity_raw_percent: float
    text_similarity_score_percent: float
    points: ScorePoints
    matched_required_skills: List[SkillResult]
    missing_required_skills: List[SkillResult]
    matched_preferred_skills: List[SkillResult]
    missing_preferred_skills: List[SkillResult]
    required_skills_total: int
    preferred_skills_total: int
    top_matching_terms: List[str]
    suggestions: List[Suggestion]


class BestMatch(BaseModel):
    role_key: str
    role_name: str
    overall_match_percent: float
    match_level: str
    recommended: bool                # false when no role is a sufficiently strong match
    message: str


class Entry(BaseModel):
    title: str
    details: List[str]


class Candidate(BaseModel):
    name: Optional[str] = None
    summary: str = ""
    sections_found: List[str]
    education: List[str]
    degrees_detected: List[str]
    experience: List[Entry]
    projects: List[Entry]
    certifications: List[str]


class Skills(BaseModel):
    all: List[str]
    technical_by_category: Dict[str, List[str]]
    soft: List[str]


class AnalysisResponse(BaseModel):
    filename: Optional[str] = None
    candidate: Candidate
    skills: Skills
    best_match: BestMatch
    roles: List[RoleResult]          # sorted best first
    scoring_method: dict
    warnings: List[str]
    disclaimer: str


class ErrorResponse(BaseModel):
    error: str                       # short machine-readable code, e.g. "unsupported_file_type"
    message: str                     # human-readable explanation


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    job_descriptions_loaded: int
    ready: bool
    roles: List[str]
    docs: str
    problems: Dict[str, str] = {}
