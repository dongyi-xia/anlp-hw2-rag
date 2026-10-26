"""Pick, per question, the short answer or the one-sentence answer, and write a new answers.json.

The decision uses only the question, never the reference answers. Two routers:
    rules  a question that asks to describe or explain (why, how does, describe, known for, what kind, significance,
           ...) gets the sentence; any other question (who, when, where, how many, which, ...) gets the short answer
    llm    the SHORT / LONG label the reader model gave the question (src.generate config name=closed@Q)

Usage:
    python -m src.route_answers --short outputs/.../G/answers.json --long outputs/.../LG_fixed/answers.json \
        --questions hw2-public/public_evaluation_data.json --router rules --out outputs/routed/rules
    python -m src.route_answers ... --router llm --labels outputs/route_gemma27b/practice/route/answers.json
"""
import argparse
import json
import re
from pathlib import Path

LONG_PATTERNS = re.compile(
    r"^(why|describe|explain)\b|^how (does|do|did|is|are|was|were|can|could|should)\b|"
    r"\b(known for|significance|what kind|what type|role|purpose|what happened)\b", re.I)


def rule_label(question):
    return "LONG" if LONG_PATTERNS.search(question.strip()) else "SHORT"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--short", required=True)
    ap.add_argument("--long", required=True)
    ap.add_argument("--questions", required=True)
    ap.add_argument("--router", choices=["rules", "llm"], required=True)
    ap.add_argument("--labels", help="answers.json of the closed@Q config (for --router llm)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    short, long_ = json.load(open(args.short)), json.load(open(args.long))
    questions = {str(q["id"]): q["question"] for q in json.load(open(args.questions))}
    if args.router == "llm":
        raw = json.load(open(args.labels))
        labels = {i: "LONG" if "LONG" in raw[i].upper() else "SHORT" for i in questions}
    else:
        labels = {i: rule_label(q) for i, q in questions.items()}
    answers = {i: long_[i] if labels[i] == "LONG" else short[i] for i in questions}

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    json.dump(answers, open(out / "answers.json", "w"), indent=2, ensure_ascii=False)
    json.dump(labels, open(out / "labels.json", "w"), indent=2)
    print(f"{out}: {sum(v == 'LONG' for v in labels.values())} of {len(labels)} questions get the sentence answer")


if __name__ == "__main__":
    main()
