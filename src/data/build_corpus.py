"""Merge every data/docs/*.jsonl into one cleaned, deduplicated corpus: data/corpus.jsonl.

Cleaning applied to every document (repairs formatting / removes noise, never changes facts):
  * HTML character codes are decoded (&gt; -> >, &amp; -> &, &#39; -> ')
  * words split across lines by a hyphen are rejoined (PDF line wrap: "exam-\\nple" -> "example")
  * junk lines are dropped: long runs of single letters/digits (seat maps, map labels, scrambled
    PDF text). Table rows ("| ... |") are never dropped, since they hold real data.
Then near-empty documents and exact duplicates (same text after normalizing whitespace/case) are
removed; duplicates are common when a site serves one page under several URLs.

Usage:  python -m src.data.build_corpus
"""
import hashlib
import html
import re
from collections import Counter

from .common import DOCS_DIR, ROOT, clean_text, read_docs, write_docs

MIN_CHARS = 150
HYPHEN_BREAK_RE = re.compile(r"([a-z])-\n([a-z])")


def is_junk_line(line):
    if "|" in line:
        return False
    toks = line.split()
    return len(toks) >= 30 and sum(len(t) == 1 for t in toks) / len(toks) >= 0.7


def clean_document(text, stats):
    decoded = html.unescape(text)
    stats["html_codes"] += decoded != text
    text = HYPHEN_BREAK_RE.sub(r"\1\2", decoded)
    stats["hyphen_joins"] += len(HYPHEN_BREAK_RE.findall(decoded))
    lines = text.splitlines()
    kept = [l for l in lines if not is_junk_line(l)]
    stats["junk_lines"] += len(lines) - len(kept)
    return clean_text("\n".join(kept))


def main():
    seen, corpus, per_source, stats = set(), [], Counter(), Counter()
    for path in sorted(DOCS_DIR.glob("*.jsonl")):
        for d in read_docs(path):
            d["text"] = clean_document(d["text"], stats)
            if len(d["text"]) < MIN_CHARS:
                continue
            key = hashlib.md5(re.sub(r"\s+", " ", d["text"].lower()).encode()).hexdigest()
            if key in seen:
                continue
            seen.add(key)
            corpus.append(d)
            per_source[d["source"]] += 1
    out = write_docs(corpus, "../corpus")
    total_chars = sum(len(d["text"]) for d in corpus)
    print(f"cleaning: decoded HTML codes in {stats['html_codes']} docs, rejoined {stats['hyphen_joins']} "
          f"hyphenated words, dropped {stats['junk_lines']} junk lines")
    print(f"{len(corpus)} docs, {total_chars / 1e6:.1f}M chars -> {out.resolve().relative_to(ROOT)}")
    for src, n in per_source.most_common():
        print(f"  {src:20s} {n}")


if __name__ == "__main__":
    main()
