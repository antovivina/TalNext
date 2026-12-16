
"""
main.py (Stage 10) - FastAPI application.
"""

import logging
import os
import shutil
import tempfile
from contextlib import asynccontextmanager
from backend import pipeline
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse


from backend.jd_analyzer import JD_FOLDER, ROLE_FILES
from backend.resume_parser import ResumeParseError
from backend.schemas import AnalysisResponse, ErrorResponse, HealthResponse

logger = logging.getLogger("resumematch")

APP_VERSION = "1.0.0"
MAX_UPLOAD_BYTES = int(os.environ.get("RESUMEMATCH_MAX_UPLOAD_MB", "10")) * 1024 * 1024

CORS_ORIGINS = [
    o.strip()
    for o in os.environ.get("RESUMEMATCH_CORS_ORIGINS", "*").split(",")
    if o.strip()
]


class ApiError(Exception):
    def __init__(self, status_code, code, message):
        self.status_code = status_code
        self.code = code
        self.message = message


def _parse_error_code(message):
    lowered = message.lower()

    if "password" in lowered:
        return "password_protected_pdf"
    if "no text found" in lowered or "scanned" in lowered:
        return "no_extractable_text"
    if "insufficient text" in lowered or "contains no text" in lowered:
        return "insufficient_text"
    if "invalid or corrupted" in lowered:
        return "corrupted_pdf"

    return "unreadable_pdf"


@asynccontextmanager
async def lifespan(app):
    app.state.jd_folder = JD_FOLDER
    app.state.context = pipeline.load_context(app.state.jd_folder)

    if not app.state.context.ready:
        logger.warning(
            "Job descriptions not ready at start-up: %s",
            app.state.context.problems
        )

    yield


app = FastAPI(
    title="ResumeMatch AI",
    version=APP_VERSION,
    description=(
        "Upload a PDF resume. The API extracts text, identifies skills, "
        "education, experience, projects and certifications, and compares "
        "the resume with five entry-level job descriptions.\n\n"
        "**Matching:** TF-IDF cosine similarity (20%) + required-skill "
        "coverage (70%) + preferred-skill coverage (10%). "
        "This is similarity-based NLP, not a trained classifier. "
        "The percentage measures resume-to-job alignment, NOT hiring probability.\n\n"
        "**Limitation:** Scanned/image-only PDFs are rejected because OCR "
        "is not implemented."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, error: ApiError):
    return JSONResponse(
        status_code=error.status_code,
        content={"error": error.code, "message": error.message}
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, error: Exception):
    logger.exception(
        "Unexpected error while handling %s",
        request.url.path
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "message": (
                "An unexpected error occurred while analysing the resume. "
                "Please try again or use a different file."
            )
        }
    )


def get_ready_context():
    context = app.state.context

    if not context.ready:
        context = pipeline.load_context(app.state.jd_folder)
        app.state.context = context

    if not context.ready:
        details = "; ".join(
            f"{key}: {message}"
            for key, message in context.problems.items()
        )

        raise ApiError(
            503,
            "job_descriptions_unavailable",
            f"Job descriptions could not be loaded. {details}"
        )

    return context


@app.get(
    "/",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Health check"
)
def health_check():
    context = app.state.context

    return {
        "status": "running",
        "service": "ResumeMatch AI",
        "version": APP_VERSION,
        "job_descriptions_loaded": len(context.jobs),
        "ready": context.ready,
        "roles": list(ROLE_FILES.values()),
        "docs": "/docs",
        "problems": context.problems,
    }


@app.post(
    "/analyze",
    response_model=AnalysisResponse,
    tags=["Analysis"],
    summary="Analyse one PDF resume",
    responses={
        400: {"model": ErrorResponse, "description": "No file or empty file"},
        413: {"model": ErrorResponse, "description": "File too large"},
        415: {"model": ErrorResponse, "description": "Unsupported file type"},
        422: {"model": ErrorResponse, "description": "Invalid or unreadable PDF"},
        503: {"model": ErrorResponse, "description": "Job descriptions unavailable"},
    },
)
def analyze(file: UploadFile | None = File(default=None)):
    if file is None or not file.filename:
        raise ApiError(
            400,
            "no_file",
            "No file was uploaded. Send a PDF in the form field named 'file'."
        )

    try:
        if Path(file.filename).suffix.lower() != ".pdf":
            raise ApiError(
                415,
                "unsupported_file_type",
                "Only PDF files (.pdf) are supported."
            )

        data = file.file.read(MAX_UPLOAD_BYTES + 1)

        if len(data) > MAX_UPLOAD_BYTES:
            raise ApiError(
                413,
                "file_too_large",
                "The uploaded file exceeds the size limit."
            )

        if len(data) == 0:
            raise ApiError(400, "empty_file", "The uploaded file is empty.")

        if b"%PDF-" not in data[:1024]:
            raise ApiError(
                422,
                "not_a_pdf",
                "The file does not look like a valid PDF."
            )

        context = get_ready_context()

        temp_folder = tempfile.mkdtemp(prefix="resumematch_")

        try:
            temp_path = Path(temp_folder) / "resume.pdf"
            temp_path.write_bytes(data)

            try:
                return pipeline.analyze_pdf_file(
                    temp_path,
                    context,
                    filename=Path(file.filename).name[:200]
                )

            except ResumeParseError as error:
                raise ApiError(
                    422,
                    _parse_error_code(str(error)),
                    str(error)
                )

        finally:
            # Explicitly remove the temporary folder after processing.
            try:
                shutil.rmtree(temp_folder)
            except OSError:
                logger.exception(
                    "Could not remove temporary folder: %s",
                    temp_folder
                )

    finally:
        file.file.close()
