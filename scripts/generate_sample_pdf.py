"""Generate sample_resume.pdf from sample_resume.txt for testing."""

from pathlib import Path

import fitz

DATA_DIR = Path(__file__).parent.parent / "data"


def main() -> None:
    text = (DATA_DIR / "sample_resume.txt").read_text(encoding="utf-8")
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    y = 72
    for line in text.splitlines():
        page.insert_text((72, y), line, fontsize=11)
        y += 14
        if y > 720:
            page = doc.new_page(width=612, height=792)
            y = 72
    out = DATA_DIR / "sample_resume.pdf"
    doc.save(out)
    doc.close()
    print(f"Created {out}")


if __name__ == "__main__":
    main()
