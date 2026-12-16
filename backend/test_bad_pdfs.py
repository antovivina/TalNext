"""
test_bad_pdfs.py
Creates deliberately bad PDFs in a TEMPORARY folder and checks that
resume_parser.py rejects each one with a clear error message.
Your real resumes are never touched. The temp folder is deleted afterwards.
"""

import tempfile
from pathlib import Path

import pymupdf

from resume_parser import extract_text_from_pdf, ResumeParseError


def make_test_files(folder):
    """Create the bad files and return a list of (description, path)."""
    cases = []

    # 1. A file that is NOT really a PDF (just text renamed to .pdf)
    fake = folder / "fake.pdf"
    fake.write_text("This is just plain text, not a real PDF.")
    cases.append(("Fake PDF (text renamed to .pdf)", fake))

    # 2. A real PDF with one blank page (empty PDF)
    empty = folder / "empty.pdf"
    doc = pymupdf.open()
    doc.new_page()
    doc.save(str(empty))
    doc.close()
    cases.append(("Empty PDF (blank page)", empty))

    # 3. A real PDF with only a few words (insufficient text)
    short = folder / "short.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Hello world")
    doc.save(str(short))
    doc.close()
    cases.append(("Very short PDF (insufficient text)", short))

    # 4. A "scanned" PDF: the page is only a picture of text, with no real text
    text_doc = pymupdf.open()
    text_doc.new_page().insert_text((72, 72), "Resume text drawn as an image " * 5)
    picture = text_doc[0].get_pixmap()
    text_doc.close()

    scanned = folder / "scanned.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(page.rect, pixmap=picture)
    doc.save(str(scanned))
    doc.close()
    cases.append(("Scanned-style PDF (image only)", scanned))

    # 5. A password-protected PDF
    locked = folder / "locked.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Secret resume content " * 10)
    doc.save(
        str(locked),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="secret",
        owner_pw="owner",
    )
    doc.close()
    cases.append(("Password-protected PDF", locked))

    # 6. A file with the wrong extension
    wrong_ext = folder / "resume.txt"
    wrong_ext.write_text("Not a PDF at all.")
    cases.append(("Wrong file type (.txt)", wrong_ext))

    # 7. A file that does not exist
    cases.append(("Missing file", folder / "does_not_exist.pdf"))

    return cases


def main():
    with tempfile.TemporaryDirectory() as temp_name:
        cases = make_test_files(Path(temp_name))

        passed = 0
        for description, path in cases:
            try:
                extract_text_from_pdf(path)
                print(f"[PROBLEM] {description}: no error was raised!")
            except ResumeParseError as error:
                passed += 1
                print(f"[OK] {description}\n       -> {error}")

        print("\n" + "=" * 60)
        print(f"SUMMARY: {passed} of {len(cases)} bad files were correctly rejected")
        print("=" * 60)


if __name__ == "__main__":
    main()