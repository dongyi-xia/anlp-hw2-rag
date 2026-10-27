"""Ingest files downloaded by hand (sites behind bot protection, e.g. pittsburghpa.gov,
alleghenycounty.us) from data/raw/manual/. Supports .pdf, .html and .txt.
An optional data/raw/manual/sources.json maps file name -> original URL.

PDF pages with no extractable text (scanned images) are OCR'd with Tesseract
(via pytesseract), after rendering the page at 300 dpi with pdfplumber. Running page
headers/footers (e.g. page numbers) are removed.

Usage:  python -m src.data.local_files
"""
import json
import re
from collections import Counter

import pdfplumber
import pytesseract

from .common import RAW_DIR, make_doc, write_docs
from .crawl import html_to_text

MANUAL = RAW_DIR / "manual"
MIN_PAGE_CHARS = 50
# "Page 3", "3 of 10", "- 3 -", and spaced-out footers like "3 | P a ge"
PAGE_NUMBER_RE = re.compile(r"[\W_]*(p\s*a\s*g\s*e\s*)?#(\s*of\s*#)?[\W_]*(p\s*a\s*g\s*e)?[\W_]*")
# files that have their own dedicated parser in structured.py
SKIP = {"2627-academic-calendar.pdf", "Events _ PPG Paints Arena.html"}


def remove_page_headers(pages, min_share=0.3, edge=3):
    """Drop running headers/footers: lines among the first/last `edge` lines of a page that recur on
    at least `min_share` of pages. Lines must repeat exactly, except page numbers ('3', '-3-',
    'Page 3 of 9'), whose digits are ignored. (Ignoring digits everywhere would wrongly drop facts
    like each department's 'Expenditures $ 52,345,678'.)"""
    def key(line):
        line = line.strip().lower()
        masked = re.sub(r"\d+", "#", line)
        return masked if PAGE_NUMBER_RE.fullmatch(masked) else line
    page_lines = [[l for l in p.splitlines() if l.strip()] for p in pages]
    counts = Counter()
    for lines in page_lines:
        counts.update({key(l) for l in lines[:edge] + lines[-edge:]})
    threshold = max(3, min_share * len(pages))
    repeated = {k for k, c in counts.items() if c >= threshold}
    cleaned = ["\n".join(l for l in lines if key(l) not in repeated) for lines in page_lines]
    return cleaned, sorted(repeated)


def pdf_to_text(path):
    pages, n_ocr = [], 0
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if len(text.strip()) < MIN_PAGE_CHARS and page.images:
                image = page.to_image(resolution=300).original
                text = pytesseract.image_to_string(image)
                n_ocr += 1
            pages.append(text)
    if n_ocr:
        print(f"  OCR'd {n_ocr}/{len(pages)} pages of {path.name}")
    pages, repeated = remove_page_headers(pages)
    if repeated:
        print(f"  removed {len(repeated)} repeated header/footer lines from {path.name}")
    return "\n\n".join(pages)


def main():
    sources = {}
    if (MANUAL / "sources.json").exists():
        sources = json.load(open(MANUAL / "sources.json"))
    docs = []
    for path in sorted(MANUAL.glob("*")):
        if path.name in SKIP:
            continue
        url = sources.get(path.name, f"file://{path.name}")
        if path.suffix.lower() == ".pdf":
            title, text = path.stem, pdf_to_text(path)
        elif path.suffix.lower() in (".html", ".htm"):
            title, text, _ = html_to_text(path.read_text(errors="ignore"), url)
        elif path.suffix.lower() == ".txt":
            title, text = path.stem, path.read_text(errors="ignore")
        else:
            continue
        print(f"{path.name}: {len(text)} chars")
        if len(text) > 100:
            docs.append(make_doc("manual", url, title, text))
    print(f"{len(docs)} docs ->", write_docs(docs, "manual"))


if __name__ == "__main__":
    main()
