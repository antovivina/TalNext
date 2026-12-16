"""
test_api.py - tests Stage 10 (the FastAPI backend), using FastAPI's built-in TestClient.
No real server needs to be running.

Run from the project root:   python backend/test_api.py
Needs: fastapi, python-multipart, httpx2   (see requirements.txt)
"""

import json
import logging
import sys
import tempfile
from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient

import main
import pipeline

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESUME_FOLDER = PROJECT_ROOT / "dataset" / "resumes"
failures = []


def check(description, condition, detail=""):
    print(("[PASS] " if condition else "[FAIL] ") + description + ("" if condition else f"   -> {detail}"))
    if not condition:
        failures.append(description)


def post(client, name, content, content_type="application/pdf"):
    return client.post("/analyze", files={"file": (name, content, content_type)})


def pdf_bytes(text=None, image_only=False, password=None):
    """Create small PDFs in memory for the tests."""
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    if image_only:
        source = pymupdf.open()
        source.new_page().insert_text((72, 72), "Resume text drawn as an image " * 6)
        pixmap = source[0].get_pixmap()
        page.insert_image(page.rect, pixmap=pixmap)
    kwargs = {}
    if password:
        kwargs = dict(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw="owner")
    data = doc.tobytes(**kwargs)
    doc.close()
    return data


def leftover_temp_folders():
    return sorted(p.name for p in Path(tempfile.gettempdir()).glob("resumematch_*"))


EXPECTED_ERRORS = {"error", "message"}

with TestClient(main.app) as client:

    print("--- A. Health check and documentation ---")
    r = client.get("/")
    body = r.json()
    check("GET / returns 200 and status 'running'", r.status_code == 200 and body["status"] == "running")
    check("GET / reports all 5 job descriptions loaded and ready",
          body["job_descriptions_loaded"] == 5 and body["ready"] is True and body["roles"] and body["problems"] == {})
    r = client.get("/docs")
    check("Swagger UI is available at /docs", r.status_code == 200 and "swagger" in r.text.lower())
    spec = client.get("/openapi.json").json()
    check("OpenAPI lists POST /analyze and GET /", "post" in spec["paths"]["/analyze"] and "get" in spec["paths"]["/"])

    print("\n--- B. Valid uploads: all 12 sample resumes ---")
    results = {}
    for pdf in sorted(RESUME_FOLDER.glob("R*.pdf")):
        r = post(client, pdf.name, pdf.read_bytes())
        ok = r.status_code == 200
        check(f"{pdf.name}: HTTP 200", ok, f"{r.status_code} {r.text[:200]}")
        if ok:
            results[pdf.stem] = r.json()

    all_ok = True
    notes = []
    for name, data in results.items():
        roles = data["roles"]
        scores = [x["overall_match_percent"] for x in roles]
        if len(roles) != 5 or len({x["role_key"] for x in roles}) != 5:
            notes.append(f"{name}: not 5 distinct roles")
        if not all(0 <= s <= 100 for s in scores):
            notes.append(f"{name}: score out of range")
        if scores != sorted(scores, reverse=True) or [x["rank"] for x in roles] != [1, 2, 3, 4, 5]:
            notes.append(f"{name}: ranking inconsistent")
        if data["best_match"]["role_key"] != roles[0]["role_key"]:
            notes.append(f"{name}: best_match is not rank 1")
        for key in ("candidate", "skills", "best_match", "roles", "scoring_method", "warnings", "disclaimer"):
            if key not in data:
                notes.append(f"{name}: missing key {key}")
        if "not a probability of being hired" not in data["disclaimer"].lower():
            notes.append(f"{name}: disclaimer missing")
    check("every response: 5 distinct roles, scores 0-100, ranks 1-5, best match = rank 1, required keys present",
          not notes, "; ".join(notes))
    check("candidate name is returned for all 12 resumes", all(d["candidate"]["name"] for d in results.values()))

    r1 = results["R01"]
    check("R01 best role is Full Stack Developer",
          r1["best_match"]["role_key"] == "full_stack_developer" and r1["best_match"]["recommended"] is True)
    check("R01 response contains skills, experience and projects",
          len(r1["skills"]["all"]) > 10 and len(r1["candidate"]["experience"]) == 3 and len(r1["candidate"]["projects"]) == 2)
    fs = next(x for x in r1["roles"] if x["role_key"] == "full_stack_developer")
    check("R01 Full Stack: missing required list is exactly ['Express.js'] (API output matches matcher)",
          [m["requirement"] for m in fs["missing_required_skills"]] == ["Express.js"])
    check("R01 Full Stack: 'Next.js or React' requirement matched (alternative skills handled)",
          any(m["requirement"] == "Next.js or React" and m["matched_with"] == "React" for m in fs["matched_required_skills"]))
    check("suggestions are returned for the best role", len(fs["suggestions"]) > 0)

    r = post(client, "again.pdf", (RESUME_FOLDER / "R06.pdf").read_bytes())
    first = results["R06"]
    second = r.json()
    first_cmp = {k: v for k, v in first.items() if k != "filename"}
    second_cmp = {k: v for k, v in second.items() if k != "filename"}
    check("uploading the same resume again gives an identical analysis (deterministic)",
          json.dumps(first_cmp, sort_keys=True) == json.dumps(second_cmp, sort_keys=True))

    print("\n--- C. Resumes that do not fit the roles ---")
    for name in ("R04", "R05"):
        d = results[name]
        check(f"{name} (no technical skills): HTTP 200, best_match.recommended is false, a warning is given",
              d["best_match"]["recommended"] is False and d["skills"]["all"] == [] and len(d["warnings"]) > 0)
        check(f"{name}: message says no sufficiently strong match",
              "no sufficiently strong match" in d["best_match"]["message"].lower())

    print("\n--- D. Invalid uploads (must return a clear error, never crash) ---")
    cases = [
        ("no file field at all",                 lambda: client.post("/analyze"),                              400, "no_file"),
        ("wrong extension (.txt)",               lambda: post(client, "resume.txt", b"hello", "text/plain"),   415, "unsupported_file_type"),
        ("Word document (.docx)",                lambda: post(client, "resume.docx", b"PK\x03\x04data"),        415, "unsupported_file_type"),
        ("empty file named .pdf",                lambda: post(client, "empty.pdf", b""),                        400, "empty_file"),
        ("text renamed to .pdf (fake PDF)",      lambda: post(client, "fake.pdf", b"This is not a PDF at all"), 422, "not_a_pdf"),
        ("corrupted PDF (valid start, garbage)", lambda: post(client, "bad.pdf", b"%PDF-1.7\n" + bytes(range(256)) * 40), 422, "corrupted_pdf"),
        ("truncated real PDF",                   lambda: post(client, "cut.pdf", (RESUME_FOLDER / "R01.pdf").read_bytes()[:700]), 422, None),
        ("blank PDF (no text)",                  lambda: post(client, "blank.pdf", pdf_bytes()),                422, "no_extractable_text"),
        ("image-only / scanned-style PDF",       lambda: post(client, "scan.pdf", pdf_bytes(image_only=True)),  422, "no_extractable_text"),
        ("PDF with only a few words",            lambda: post(client, "short.pdf", pdf_bytes("Hello world")),   422, "insufficient_text"),
        ("password-protected PDF",               lambda: post(client, "locked.pdf", pdf_bytes("Secret resume " * 12, password="secret")), 422, "password_protected_pdf"),
        ("file larger than the limit",           lambda: post(client, "huge.pdf", b"%PDF-1.7\n" + b"0" * (main.MAX_UPLOAD_BYTES + 10)), 413, "file_too_large"),
    ]
    for description, send, expected_status, expected_code in cases:
        r = send()
        body = r.json()
        good = r.status_code == expected_status and set(body) == EXPECTED_ERRORS and body["message"]
        if expected_code:
            good = good and body["error"] == expected_code
        check(f"{description}: HTTP {expected_status}" + (f" / {expected_code}" if expected_code else ""),
              good, f"got {r.status_code} {body}")

    check("uppercase extension .PDF is accepted", post(client, "RESUME.PDF", (RESUME_FOLDER / "R02.pdf").read_bytes()).status_code == 200)
    r = post(client, "../../evil name.pdf", (RESUME_FOLDER / "R02.pdf").read_bytes())
    check("a malicious file name is harmless (200, only the base name is echoed)",
          r.status_code == 200 and r.json()["filename"] == "evil name.pdf")
    check("wrong HTTP method is rejected (GET /analyze -> 405)", client.get("/analyze").status_code == 405)

    print("\n--- E. Temporary files and privacy ---")
    check("no temporary resume folders are left behind after all those requests", leftover_temp_folders() == [],
          str(leftover_temp_folders()))
    stored = [p for p in PROJECT_ROOT.rglob("*.pdf") if "dataset" not in p.parts]
    check("no uploaded PDF was stored anywhere in the project", stored == [], str(stored))

    print("\n--- F. CORS ---")
    r = client.get("/", headers={"Origin": "http://localhost:5173"})
    check("CORS header present for a browser request from another origin",
          r.headers.get("access-control-allow-origin") in ("*", "http://localhost:5173"))
    r = client.options("/analyze", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"})
    check("CORS pre-flight (OPTIONS /analyze) succeeds", r.status_code == 200 and "access-control-allow-origin" in r.headers)

    print("\n--- G. Server-side problems ---")
    real_folder = main.app.state.jd_folder
    real_context = main.app.state.context

    with tempfile.TemporaryDirectory() as empty_folder:
        main.app.state.jd_folder = empty_folder          # a folder with NO job description files
        main.app.state.context = pipeline.load_context(empty_folder)
        r = post(client, "R01.pdf", (RESUME_FOLDER / "R01.pdf").read_bytes())
        check("missing job description files -> HTTP 503 with a clear message",
              r.status_code == 503 and r.json()["error"] == "job_descriptions_unavailable", f"{r.status_code} {r.text[:150]}")
        health = client.get("/").json()
        check("GET / reports ready=false while job descriptions are missing", health["ready"] is False and len(health["problems"]) == 5)

        (Path(empty_folder) / "software_developer.txt").write_text("")   # an EMPTY file
        r = post(client, "R01.pdf", (RESUME_FOLDER / "R01.pdf").read_bytes())
        check("an empty job description file is also reported (503)", r.status_code == 503 and "empty" in r.json()["message"].lower())

    main.app.state.jd_folder = real_folder                # restore: the API recovers by itself
    r = post(client, "R01.pdf", (RESUME_FOLDER / "R01.pdf").read_bytes())
    check("once the job descriptions are available again, the API recovers without a restart", r.status_code == 200)

    original = pipeline.analyze_pdf_file
    def explode(*args, **kwargs):
        raise RuntimeError("secret internal detail /home/user/x.py")
    pipeline.analyze_pdf_file = explode
    logging.getLogger("resumematch").disabled = True     # the server logs this deliberate crash; keep test output clean
    with TestClient(main.app, raise_server_exceptions=False) as quiet_client:
        r = post(quiet_client, "R01.pdf", (RESUME_FOLDER / "R01.pdf").read_bytes())
    logging.getLogger("resumematch").disabled = False
    pipeline.analyze_pdf_file = original
    check("an unexpected bug -> HTTP 500 with a generic message (no internal details leaked)",
          r.status_code == 500 and r.json()["error"] == "internal_error" and "secret" not in r.text)
    check("temporary folders are still cleaned up after a crash", leftover_temp_folders() == [])

print("\n" + ("ALL API TESTS PASSED" if not failures else f"{len(failures)} TEST(S) FAILED"))
sys.exit(1 if failures else 0)
