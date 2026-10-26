"""Build and use the search indexes.

Indexes live in data/index/<chunking>/:
    bm25/                  BM25 keyword index
    dense-<model-slug>/    FAISS index + meta.json for one embedding model

Build:   python -m src.retrieval.search build --chunks sentence --model BAAI/bge-small-en-v1.5
Search:  python -m src.retrieval.search query --chunks sentence --method hybrid_rrf "When did the Duquesne Incline open?"
         add --rerank to rerank the top RERANK_DEPTH results with a cross-encoder (see rerank.py)
"""
import argparse
import json
import time
from pathlib import Path

from . import hybrid
from .dense import DenseRetriever
from .sparse import BM25Retriever

ROOT = Path(__file__).resolve().parents[2]
CHUNK_DIR = ROOT / "data" / "chunks"
INDEX_DIR = ROOT / "data" / "index"
METHODS = ["sparse", "dense", "hybrid_rrf", "hybrid_weighted"]
CANDIDATES = 100  # how many results each retriever contributes before fusion
RERANK_DEPTH = 30  # how many first-stage results the cross-encoder re-scores


def slug(model_name):
    return model_name.split("/")[-1]


def load_chunks(chunking):
    with open(CHUNK_DIR / f"{chunking}.jsonl") as f:
        return [json.loads(line) for line in f]


def build(chunking, model_name, skip_bm25=False):
    chunks = load_chunks(chunking)
    texts = [c["text"] for c in chunks]
    out = INDEX_DIR / chunking
    out.mkdir(parents=True, exist_ok=True)
    if not skip_bm25:
        t = time.time()
        BM25Retriever.build(texts).save(out / "bm25")
        print(f"BM25 index: {len(texts)} chunks in {time.time() - t:.0f}s -> {out / 'bm25'}", flush=True)
    if model_name:
        t = time.time()
        DenseRetriever.build(model_name, texts).save(out / f"dense-{slug(model_name)}")
        print(f"Dense index ({model_name}): {len(texts)} chunks in {(time.time() - t) / 60:.1f} min", flush=True)


class Searcher:
    """Load one chunking's chunks + indexes and search them with any method."""

    def __init__(self, chunking="sentence", model_name="BAAI/bge-small-en-v1.5", reranker=None):
        self.chunks = load_chunks(chunking)
        self.sparse = BM25Retriever.load(INDEX_DIR / chunking / "bm25")
        self.dense = DenseRetriever.load(INDEX_DIR / chunking / f"dense-{slug(model_name)}") if model_name else None
        self.reranker = reranker  # a rerank.Reranker, or None

    def search(self, query, method="hybrid_rrf", k=5, alpha=0.5, rerank=False):
        """Return the top-k chunks (dicts) with a 'score' field, best first.
        With rerank=True, the top RERANK_DEPTH first-stage results are re-scored by the cross-encoder."""
        if rerank:
            first = self.search(query, method, max(k, RERANK_DEPTH), alpha)
            return self.reranker.rerank(query, first, k)
        if method == "sparse":
            results = self.sparse.search(query, k)
        elif method == "dense":
            results = self.dense.search(query, k)
        else:
            s, d = self.sparse.search(query, CANDIDATES), self.dense.search(query, CANDIDATES)
            results = hybrid.rrf([s, d], top_k=k) if method == "hybrid_rrf" else hybrid.weighted(s, d, alpha, top_k=k)
        return [{**self.chunks[i], "score": score} for i, score in results]


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--chunks", default="sentence")
    b.add_argument("--model", default="BAAI/bge-small-en-v1.5")
    b.add_argument("--skip-bm25", action="store_true")
    q = sub.add_parser("query")
    q.add_argument("question")
    q.add_argument("--chunks", default="sentence")
    q.add_argument("--model", default="BAAI/bge-small-en-v1.5")
    q.add_argument("--method", default="hybrid_rrf", choices=METHODS)
    q.add_argument("-k", type=int, default=5)
    q.add_argument("--rerank", action="store_true")
    args = ap.parse_args()
    if args.cmd == "build":
        build(args.chunks, args.model, args.skip_bm25)
    else:
        reranker = None
        if args.rerank:
            from .rerank import Reranker
            reranker = Reranker()
        searcher = Searcher(args.chunks, args.model, reranker)
        for r in searcher.search(args.question, args.method, args.k, rerank=args.rerank):
            print(f"[{r['score']:.3f}] {r['chunk_id']}  ({r['source']})\n{r['text'][:400]}\n")


if __name__ == "__main__":
    main()
