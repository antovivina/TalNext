"""
test_resume_parser.py
Runs the PDF parser on every resume in dataset/resumes/ and prints a report.
This script only READS the PDFs. It never changes them.
"""

from pathlib import Path

from resume_parser import extract_text_from_pdf, ResumeParseError

# Find the resumes folder, no matter where we run the script from.
# __file__ is this script's location (backend/), so .parent.parent is the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESUME_FOLDER = PROJECT_ROOT / "dataset" / "resumes"


def main():
    pdf_files = sorted(RESUME_FOLDER.glob("*.pdf"))

    if not pdf_files:
        print(f"No PDF files found in {RESUME_FOLDER}")
        return

    print(f"Testing {len(pdf_files)} resumes from: {RESUME_FOLDER}\n")

    success = []
    failed = []

    for pdf in pdf_files:
        try:
            text = extract_text_from_pdf(pdf)
            success.append(pdf.name)

            # Show a short one-line preview so we can eyeball the result
            preview = " ".join(text.split())[:120]
            print(f"[OK]     {pdf.name:10} | {len(text):6} characters | {preview}...")

        except ResumeParseError as error:
            failed.append((pdf.name, str(error)))
            print(f"[FAILED] {pdf.name:10} | {error}")

    # Final summary
    print("\n" + "=" * 60)
    print(f"SUMMARY: {len(success)} succeeded, {len(failed)} failed")
    print("=" * 60)

    if failed:
        print("\nProblem files:")
        for name, reason in failed:
            print(f"  - {name}: {reason}")


if __name__ == "__main__":
    main()