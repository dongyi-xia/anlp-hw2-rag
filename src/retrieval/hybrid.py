"""Combine sparse and dense result lists.

Both functions take result lists [(chunk_index, score), ...] (best first) and return one merged
list in the same format.

  rrf      - Reciprocal Rank Fusion (Cormack et al., 2009): score = sum over lists of 1 / (k + rank).
             Uses only ranks, so the very different BM25 and cosine score scales don't matter.
  weighted - min-max normalize each list's scores to [0, 1], then
             score = alpha * dense + (1 - alpha) * sparse  (missing from a list = 0).
"""
from collections import defaultdict


def rrf(result_lists, k=60, top_k=10):
    fused = defaultdict(float)
    for results in result_lists:
        for rank, (idx, _) in enumerate(results, start=1):
            fused[idx] += 1.0 / (k + rank)
    return sorted(fused.items(), key=lambda x: -x[1])[:top_k]


def _minmax(results):
    if not results:
        return {}
    scores = [s for _, s in results]
    lo, hi = min(scores), max(scores)
    return {idx: (s - lo) / (hi - lo) if hi > lo else 1.0 for idx, s in results}


def weighted(sparse_results, dense_results, alpha=0.5, top_k=10):
    sparse, dense = _minmax(sparse_results), _minmax(dense_results)
    fused = {idx: alpha * dense.get(idx, 0.0) + (1 - alpha) * sparse.get(idx, 0.0)
             for idx in set(sparse) | set(dense)}
    return sorted(fused.items(), key=lambda x: -x[1])[:top_k]
