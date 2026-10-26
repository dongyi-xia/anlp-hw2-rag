"""Split corpus documents into retrieval-sized chunks.

Three strategies (compared later in the experiments):
  fixed     - fixed windows of `max_words` words with `overlap` words repeated between windows
  sentence  - whole sentences packed up to `max_words`, with ~`overlap` words of sentences repeated
  paragraph - whole paragraphs packed up to `max_words`, new chunk at each section heading (tiny sections
              are merged into the next), no overlap

Edge cases:
  * short documents (e.g. one artwork record) become a single chunk
  * a sentence/paragraph longer than `max_words` is split into fixed word windows
  * list-like documents (schedules, calendar, tax rates: one fact per line) are never cut mid-line,
    because short lines are kept as units instead of being sentence-split
  * every chunk starts with its document title, so it still makes sense on its own

Output: data/chunks/<strategy>.jsonl, one chunk per line:
    {"chunk_id", "doc_id", "source", "url", "title", "text"}

Usage:  python -m src.chunking [--strategy all|fixed|sentence|paragraph] [--max-words 200] [--overlap 40]
"""
import argparse
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "corpus.jsonl"
OUT_DIR = ROOT / "data" / "chunks"

MIN_WORDS = 50  # paragraph strategy: merge sections shorter than this into the next one
LINE_UNIT_WORDS = 40  # lines up to this many words are kept whole (list items, headings, short paragraphs)
HEADING_RE = re.compile(r"^=+\s*(.+?)\s*=+$")  # Wikipedia section headings, e.g. "== History =="
# don't end a sentence after common abbreviations / initials ("St. Louis", "Pa.", "J. Heinz")
ABBREVS = ["Mr", "Mrs", "Ms", "Dr", "St", "Jr", "Sr", "vs", "Pa", "Ave", "Mt", "Ft", "ft", "approx", "Inc", "Co", "U.S", "a.m", "p.m", "[A-Z]"]
ABBREV = "".join(rf"(?<!\b{a}\.)" if a != "[A-Z]" else r"(?<!\b[A-Z]\.)" for a in ABBREVS)
SENT_END_RE = re.compile(ABBREV + r"(?<=[.!?])[\"”’)]?\s+(?=[\"“(]?[A-Z0-9])")


def split_sentences(text):
    return [s.strip() for s in SENT_END_RE.split(text) if s.strip()]


def word_windows(words, size, overlap):
    step = max(size - overlap, 1)
    return [words[i:i + size] for i in range(0, max(len(words) - overlap, 1), step)]


def clean_lines(text):
    """Non-empty lines; Wikipedia headings become plain text marked as headings."""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = HEADING_RE.match(line)
        out.append(("heading", m.group(1)) if m else ("text", line))
    return out


def pack(units, max_words, overlap):
    """Greedily pack text units into chunks of <= max_words; repeat trailing units (~overlap words)."""
    chunks, cur, cur_len = [], [], 0
    for u in units:
        n = len(u.split())
        if n > max_words:  # oversized unit: flush, then cut it into word windows
            if cur:
                chunks.append(cur)
            chunks += [[" ".join(w)] for w in word_windows(u.split(), max_words, overlap)]
            cur, cur_len = [], 0
            continue
        if cur and cur_len + n > max_words:
            chunks.append(cur)
            keep, kept = [], 0
            for prev in reversed(cur):  # carry the last few units over as overlap
                k = len(prev.split())
                if kept + k > overlap:
                    break
                keep.insert(0, prev)
                kept += k
            cur, cur_len = keep, kept
        cur.append(u)
        cur_len += n
    if cur:
        chunks.append(cur)
    return [" ".join(c) if all(len(x.split()) > LINE_UNIT_WORDS for x in c) else "\n".join(c) for c in chunks]


def chunk_fixed(text, max_words, overlap):
    return [" ".join(w) for w in word_windows(text.split(), max_words, overlap)]


def chunk_sentence(text, max_words, overlap):
    units = []
    for kind, line in clean_lines(text):
        if kind == "heading" or len(line.split()) <= LINE_UNIT_WORDS:
            units.append(line)
        else:
            units += split_sentences(line)
    return pack(units, max_words, overlap)


def chunk_paragraph(text, max_words, overlap):
    sections, cur = [], []
    for kind, line in clean_lines(text):
        # start a new section at a heading, unless the current one is still tiny (then merge them)
        if kind == "heading" and cur and sum(len(x.split()) for x in cur) >= MIN_WORDS:
            sections.append(cur)
            cur = []
        if kind == "heading" or len(line.split()) <= max_words:
            cur.append(line)
        else:  # paragraph too long: split into sentence groups
            cur += pack(split_sentences(line), max_words, 0)
    if cur:
        sections.append(cur)
    chunks = [c for sec in sections for c in pack(sec, max_words, 0)]
    # a tiny leftover at the end of a section joins the previous chunk if it fits
    merged = []
    for c in chunks:
        if merged and len(c.split()) < MIN_WORDS and len(merged[-1].split()) + len(c.split()) <= max_words:
            merged[-1] += "\n" + c
        else:
            merged.append(c)
    return merged


STRATEGIES = {"fixed": chunk_fixed, "sentence": chunk_sentence, "paragraph": chunk_paragraph}


def chunk_corpus(strategy, max_words, overlap):
    fn = STRATEGIES[strategy]
    chunks = []
    with open(CORPUS) as f:
        for line in f:
            d = json.loads(line)
            text = d["text"]
            pieces = [text] if len(text.split()) <= max_words else fn(text, max_words, overlap)
            for i, piece in enumerate(pieces):
                chunks.append({"chunk_id": f"{d['id']}#{i}", "doc_id": d["id"], "source": d["source"],
                               "url": d["url"], "title": d["title"], "text": f"{d['title']}\n{piece.strip()}"})
    return chunks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", default="all", choices=["all", *STRATEGIES])
    ap.add_argument("--max-words", type=int, default=200)
    ap.add_argument("--overlap", type=int, default=40)
    args = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for strategy in STRATEGIES if args.strategy == "all" else [args.strategy]:
        chunks = chunk_corpus(strategy, args.max_words, args.overlap)
        path = OUT_DIR / f"{strategy}.jsonl"
        with open(path, "w") as f:
            for c in chunks:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
        lens = [len(c["text"].split()) for c in chunks]
        print(f"{strategy:9s}: {len(chunks):6d} chunks | words per chunk: median {statistics.median(lens):.0f}, "
              f"mean {statistics.mean(lens):.0f}, max {max(lens)} -> {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
