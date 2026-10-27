"""Shared helpers for building the knowledge resource.

Every collector writes JSON Lines files to data/docs/, one document per line:
    {"id": str, "source": str, "url": str, "title": str, "text": str}
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
DOCS_DIR = ROOT / "data" / "docs"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/129.0 Safari/537.36 (CMU 11-711 course project)"
)


def clean_text(text: str) -> str:
    text = text.replace("\xa0", " ").replace("​", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def doc_id(source: str, url: str) -> str:
    return f"{source}-{hashlib.md5(url.encode()).hexdigest()[:12]}"


def make_doc(source: str, url: str, title: str, text: str) -> dict:
    return {"id": doc_id(source, url), "source": source, "url": url,
            "title": clean_text(title or ""), "text": clean_text(text)}


def write_docs(docs, name: str) -> Path:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    path = DOCS_DIR / f"{name}.jsonl"
    with open(path, "w") as f:
        for d in docs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return path


def read_docs(path):
    with open(path) as f:
        return [json.loads(line) for line in f]
