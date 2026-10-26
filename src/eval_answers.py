"""Score system answers against the practice set (public_evaluation_data.json).

Standard token-overlap metrics, following SQuAD (Rajpurkar et al., 2016, section 6.1), as the handout asks:
answers are normalized (lowercase, punctuation and the articles a/an/the removed, whitespace collapsed),
then compared word by word.
  - exact match: normalized answer == normalized reference
  - F1:          harmonic mean of word-overlap precision and recall
  - recall:      share of the reference's words that appear in the answer
  - ROUGE-L:     F-measure based on the longest common subsequence of words
Each metric takes the best score over a question's reference answers, then averages over all questions.
This is our own implementation of the official metrics; the official scorer may differ in small details.

Usage:  python -m src.eval_answers outputs/run1/answers.json [outputs/run2/answers.json ...]
Output: a table on stdout; with --save, results/answer_eval.md and per-question scores next to each answers file
"""
import argparse
import json
import re
import string
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = ROOT / "hw2-public" / "public_evaluation_data.json"
METRICS = ["em", "f1", "recall", "rouge_l"]


def normalize(s):
    s = s.lower().replace("’", "'").replace("–", " ").replace("—", " ")
    s = "".join(ch for ch in s if ch not in set(string.punctuation) | {"“", "”", "‘"})
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def lcs_len(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]


def score_pair(pred, ref):
    p, r = normalize(pred).split(), normalize(ref).split()
    out = {"em": float(p == r)}
    common = sum((Counter(p) & Counter(r)).values())
    if not p or not r:
        out.update(f1=float(p == r), recall=float(p == r), rouge_l=float(p == r))
        return out
    prec, rec = common / len(p), common / len(r)
    out["f1"] = 2 * prec * rec / (prec + rec) if common else 0.0
    out["recall"] = rec
    lcs = lcs_len(p, r)
    lp, lr = lcs / len(p), lcs / len(r)
    out["rouge_l"] = 2 * lp * lr / (lp + lr) if lcs else 0.0
    return out


def score_question(pred, refs):
    pairs = [score_pair(pred, ref) for ref in refs]
    return {m: max(s[m] for s in pairs) for m in METRICS}


def load_answers(path):
    answers = json.load(open(path))
    answers.pop("andrewid", None)
    return {str(k): (v or "") for k, v in answers.items()}


def evaluate(path, data):
    answers = load_answers(path)
    per_q = []
    for ex in data:
        pred = answers.get(str(ex["id"]), "")
        per_q.append({"id": ex["id"], "pred": pred, "answers": ex["answers"], **score_question(pred, ex["answers"])})
    means = {m: sum(q[m] for q in per_q) / len(per_q) for m in METRICS}
    missing = sum(str(ex["id"]) not in answers for ex in data)
    return means, per_q, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("answer_files", nargs="+")
    ap.add_argument("--save", action="store_true", help="write results/answer_eval.md and per-question files")
    args = ap.parse_args()
    data = json.load(open(EVAL_PATH))
    rows = []
    for path in args.answer_files:
        means, per_q, missing = evaluate(path, data)
        name = Path(path).parent.name
        rows.append((name, means))
        if missing:
            print(f"warning: {name} has no answer for {missing} questions (scored as empty)")
        if args.save:
            with open(Path(path).parent / "scores_per_question.jsonl", "w") as f:
                for q in per_q:
                    f.write(json.dumps(q) + "\n")
    header = f"| System | EM | F1 | Recall | ROUGE-L |\n|---|---|---|---|---|\n"
    lines = [f"| {name} | " + " | ".join(f"{m[k]:.3f}" for k in METRICS) + " |" for name, m in rows]
    table = header + "\n".join(lines)
    print(f"Scored on all {len(data)} questions in public_evaluation_data.json\n\n{table}")
    if args.save:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "answer_eval.md", "w") as f:
            f.write(f"# Answer scores on the practice set\n\nAll {len(data)} questions in `public_evaluation_data.json`; "
                    "SQuAD-style normalization, best score over each question's reference answers.\n\n" + table + "\n")


if __name__ == "__main__":
    main()
