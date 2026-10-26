# Retrieval answer recall@k on the practice set (reranked by BAAI/bge-reranker-base)

Scored on 121 of 157 questions in `public_evaluation_data.json` (those with a reference answer of <= 6 words). A question counts as found if any reference answer appears in the top-k chunks.

| Chunking | Embedding model | Method | R@1 | R@3 | R@5 | R@10 |
|---|---|---|---|---|---|---|
| fixed | - | sparse+rerank | 0.678 | 0.785 | 0.818 | 0.835 |
| fixed | bge-small-en-v1.5 | dense+rerank | 0.702 | 0.793 | 0.810 | 0.835 |
| fixed | bge-small-en-v1.5 | hybrid_rrf+rerank | 0.702 | 0.802 | 0.851 | 0.851 |
| fixed | bge-small-en-v1.5 | hybrid_weighted+rerank | 0.694 | 0.802 | 0.843 | 0.851 |
| sentence | - | sparse+rerank | 0.702 | 0.785 | 0.810 | 0.835 |
| sentence | bge-small-en-v1.5 | dense+rerank | 0.702 | 0.802 | 0.810 | 0.826 |
| sentence | bge-small-en-v1.5 | hybrid_rrf+rerank | 0.702 | 0.802 | 0.843 | 0.851 |
| sentence | bge-small-en-v1.5 | hybrid_weighted+rerank | 0.711 | 0.785 | 0.826 | 0.843 |
| paragraph | - | sparse+rerank | 0.694 | 0.785 | 0.818 | 0.826 |
| paragraph | bge-small-en-v1.5 | dense+rerank | 0.686 | 0.760 | 0.793 | 0.810 |
| paragraph | bge-small-en-v1.5 | hybrid_rrf+rerank | 0.694 | 0.810 | 0.835 | 0.860 |
| paragraph | bge-small-en-v1.5 | hybrid_weighted+rerank | 0.694 | 0.793 | 0.826 | 0.851 |
