"""Sanity check for the knowledge resource: for each dev question, does any short
reference answer appear verbatim (case/punctuation-insensitive) somewhere in the corpus?

This is an upper bound on what retrieval can find. Questions whose answers are all long
free-form sentences can't be checked this way and are reported separately.

Usage:  python -m src.data.coverage [path/to/eval.json]
"""
import json
import re
import sys
from collections import defaultdict

from .common import ROOT, read_docs

MAX_ANSWER_WORDS = 6


def norm(s):
    s = s.lower().replace("’", "'").replace("“", '"').replace("”", '"').replace("–", "-")
    return re.sub(r"\s+", " ", re.sub(r"[^\w$@#.'\- ]", " ", s)).strip()


def main(eval_path):
    corpus = read_docs(ROOT / "data" / "corpus.jsonl")
    blob = "\n".join(norm(d["text"]) for d in corpus)
    data = json.load(open(eval_path))
    found, missing, unchecked = [], [], []
    for ex in data:
        short = [a for a in ex["answers"] if len(a.split()) <= MAX_ANSWER_WORDS]
        if not short:
            unchecked.append(ex)
        elif any(norm(a) in blob for a in short):
            found.append(ex)
        else:
            missing.append(ex)
    checked = len(found) + len(missing)
    print(f"{len(data)} questions: {len(found)}/{checked} short answers found in corpus "
          f"({100 * len(found) / max(checked, 1):.0f}%), {len(unchecked)} long-answer questions not checked\n")
    print("MISSING:")
    for ex in missing:
        print(f"  - {ex['question']}  ->  {ex['answers'][-1]}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "hw2-public" / "public_evaluation_data.json")
