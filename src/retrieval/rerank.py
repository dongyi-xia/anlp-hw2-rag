"""Cross-encoder reranking of retrieved chunks.

A bi-encoder (dense.py) embeds the question and each chunk separately and compares the two vectors.
A cross-encoder reads the question and one chunk together in a single pass, so it can look at how
the words of the two relate; this is more accurate but too slow to run on every chunk. So we only
rerank the top candidates that first-stage retrieval (sparse / dense / hybrid) returns.
"""
import numpy as np
from sentence_transformers import CrossEncoder

from .dense import DEVICE

DEFAULT_RERANKER = "BAAI/bge-reranker-base"


class Reranker:
    def __init__(self, model_name=DEFAULT_RERANKER, max_length=512):
        self.model_name = model_name
        self.model = CrossEncoder(model_name, device=DEVICE, max_length=max_length)

    def rerank(self, query, chunks, k=5, batch_size=16):
        """Score each chunk dict against the query; return the top-k, best first, with 'score' replaced
        by the cross-encoder score and the first-stage score kept as 'retrieval_score'."""
        if not chunks:
            return []
        scores = self.model.predict([(query, c["text"]) for c in chunks], batch_size=batch_size,
                                    show_progress_bar=False)
        order = np.argsort(-scores)[:k]
        return [{**chunks[i], "retrieval_score": chunks[i]["score"], "score": float(scores[i])} for i in order]
