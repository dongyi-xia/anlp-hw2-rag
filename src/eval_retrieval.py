"""Score retrieval on the public practice set (public_evaluation_data.json).

Metric: answer recall@k - the share of questions where at least one reference answer appears
(case/punctuation-insensitive substring) in the text of the top-k retrieved chunks.

Only questions with at least one short reference answer (<= 6 words) are scored, because long
free-form reference answers (e.g. a full sentence) almost never appear word-for-word in a chunk.
The number of scored questions is printed with the results.

Compared: chunking (fixed / sentence / paragraph) x embedding model x retrieval method
(sparse BM25, dense FAISS, hybrid RRF, hybrid weighted with alpha=0.5).

Usage:  python -m src.eval_retrieval
        python -m src.eval_retrieval --rerank BAAI/bge-reranker-base   (bge-small only, each method + reranking)
        python -m src.eval_retrieval --models BAAI/bge-base-en-v1.5 BAAI/bge-large-en-v1.5 --chunkings fixed paragraph \
            --suffix _embedders   (other embedding models; their dense indexes must be built first)
Output: results/retrieval_eval.md (table) and results/retrieval_eval_per_question.jsonl
        with --rerank: results/retrieval_eval_rerank-<model>.md / _per_question.jsonl
"""
import argparse
import json
import re
import time
from pathlib import Path

from .retrieval.search import Searcher

ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = ROOT / "hw2-public" / "public_evaluation_data.json"
OUT_DIR = ROOT / "results"
CHUNKINGS = ["fixed", "sentence", "paragraph"]
MODELS = ["BAAI/bge-small-en-v1.5", "sentence-transformers/all-MiniLM-L6-v2"]
METHODS = ["sparse", "dense", "hybrid_rrf", "hybrid_weighted"]
KS = [1, 3, 5, 10]
MAX_ANSWER_WORDS = 6


def norm(s):
    s = s.lower().replace("’", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", re.sub(r"[^\w$@#.'\- ]", " ", s)).strip()


def load_questions():
    data = json.load(open(EVAL_PATH))
    qs = []
    for ex in data:
        short = [norm(a) for a in ex["answers"] if len(a.split()) <= MAX_ANSWER_WORDS]
        if short:
            qs.append({"id": ex["id"], "question": ex["question"], "answers": short})
    return qs, len(data)


def first_hit_rank(results, answers):
    for rank, r in enumerate(results, start=1):
        text = norm(r["text"])
        if any(a in text for a in answers):
            return rank
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerank", help="cross-encoder model; scores every method with reranking (bge-small only)")
    ap.add_argument("--models", nargs="+", default=MODELS, help="embedding models (the first one also scores BM25)")
    ap.add_argument("--chunkings", nargs="+", default=CHUNKINGS)
    ap.add_argument("--suffix", default="", help="added to the output file names")
    args = ap.parse_args()
    reranker, models, suffix = None, args.models, args.suffix
    if args.rerank:
        from .retrieval.rerank import Reranker
        reranker, models, suffix = Reranker(args.rerank), MODELS[:1], f"_rerank-{args.rerank.split('/')[-1]}"
    qs, n_total = load_questions()
    print(f"scoring {len(qs)} of {n_total} practice questions (those with a short reference answer)\n")
    OUT_DIR.mkdir(exist_ok=True)
    rows, per_q = [], []
    for chunking in args.chunkings:
        for model in models:
            searcher = Searcher(chunking, model, reranker)
            for method in METHODS:
                if method == "sparse" and model != models[0]:
                    continue  # BM25 does not use an embedding model; score it once per chunking
                t = time.time()
                ranks = []
                for q in qs:
                    rank = first_hit_rank(searcher.search(q["question"], method, k=max(KS), rerank=bool(reranker)), q["answers"])
                    ranks.append(rank)
                    per_q.append({"id": q["id"], "chunking": chunking, "model": model.split("/")[-1],
                                  "method": method + ("+rerank" if reranker else ""), "rank": rank})
                recall = {k: sum(r is not None and r <= k for r in ranks) / len(qs) for k in KS}
                label = "-" if method == "sparse" else model.split("/")[-1]
                rows.append((chunking, label, method + ("+rerank" if reranker else ""), recall))
                print(f"{chunking:9s} {label:22s} {method:16s} "
                      + "  ".join(f"R@{k}={recall[k]:.3f}" for k in KS) + f"   ({time.time() - t:.0f}s)", flush=True)

    with open(OUT_DIR / f"retrieval_eval{suffix}.md", "w") as f:
        f.write(f"# Retrieval answer recall@k on the practice set{' (reranked by ' + args.rerank + ')' if reranker else ''}\n\n"
                f"Scored on {len(qs)} of {n_total} questions in `public_evaluation_data.json` "
                f"(those with a reference answer of <= {MAX_ANSWER_WORDS} words). A question counts as found "
                f"if any reference answer appears in the top-k chunks.\n\n"
                "| Chunking | Embedding model | Method | " + " | ".join(f"R@{k}" for k in KS) + " |\n"
                "|---|---|---|" + "---|" * len(KS) + "\n")
        for chunking, label, method, recall in rows:
            f.write(f"| {chunking} | {label} | {method} | " + " | ".join(f"{recall[k]:.3f}" for k in KS) + " |\n")
    with open(OUT_DIR / f"retrieval_eval{suffix}_per_question.jsonl", "w") as f:
        for p in per_q:
            f.write(json.dumps(p) + "\n")
    print(f"\nsaved -> {(OUT_DIR / f'retrieval_eval{suffix}.md').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
