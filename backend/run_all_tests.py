"""
run_all_tests.py - runs every test script and prints one summary table.

Run from the project root:   python backend/run_all_tests.py
Exit code is 0 only if ALL test scripts pass.
"""

import subprocess
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND.parent

TESTS = [
    ("Stage 3  PDF extraction (12 resumes)", "test_resume_parser.py", "SUMMARY: 12 succeeded, 0 failed"),
    ("Stage 3  Invalid PDFs (7 bad files)", "test_bad_pdfs.py", "SUMMARY: 7 of 7 bad files were correctly rejected"),
    ("Stage 4-6  Preprocessing, resumes, job descriptions", "test_batch1.py", "Loaded 5 of 5 job descriptions."),
    ("Stage 7  TF-IDF feature extraction", "test_stage7_tfidf.py", "ALL STAGE 7 TESTS PASSED"),
    ("Stage 8  Cosine similarity + skill matching", "test_stage8_matcher.py", "ALL STAGE 8 TESTS PASSED"),
    ("Stage 9  Scoring + recommendation", "test_stage9_recommendation.py", "ALL STAGE 9 TESTS PASSED"),
    ("Stage 10  FastAPI backend", "test_api.py", "ALL API TESTS PASSED"),
    ("Stage 12  End-to-end evaluation", "test_stage12_evaluation.py", "ALL STAGE 12 TESTS PASSED"),
]


def main():
    results = []
    for title, script, success_text in TESTS:
        started = time.time()
        process = subprocess.run([sys.executable, str(BACKEND / script)], cwd=PROJECT_ROOT,
                                 capture_output=True, text=True)
        passed = process.returncode == 0 and success_text in process.stdout
        results.append((title, passed, time.time() - started, process))

    print("\n" + "=" * 78)
    print(f"{'TEST SCRIPT':58} {'RESULT':8} {'TIME':>6}")
    print("=" * 78)
    for title, passed, seconds, _ in results:
        print(f"{title:58} {'PASS' if passed else 'FAIL':8} {seconds:5.1f}s")
    print("=" * 78)

    failed = [r for r in results if not r[1]]
    for title, _, _, process in failed:
        print(f"\n--- Output of failed script: {title} ---")
        print(process.stdout[-3000:])
        print(process.stderr[-1500:])

    print(f"\n{len(results) - len(failed)} of {len(results)} test scripts passed.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
