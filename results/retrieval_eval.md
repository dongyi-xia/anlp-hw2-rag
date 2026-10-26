# Retrieval answer recall@k on the practice set

Scored on 121 of 157 questions in `public_evaluation_data.json` (those with a reference answer of <= 6 words). A question counts as found if any reference answer appears in the top-k chunks.

| Chunking | Embedding model | Method | R@1 | R@3 | R@5 | R@10 |
|---|---|---|---|---|---|---|
| fixed | - | sparse | 0.645 | 0.752 | 0.777 | 0.802 |
| fixed | bge-small-en-v1.5 | dense | 0.595 | 0.760 | 0.793 | 0.835 |
| fixed | bge-small-en-v1.5 | hybrid_rrf | 0.678 | 0.785 | 0.826 | 0.835 |
| fixed | bge-small-en-v1.5 | hybrid_weighted | 0.686 | 0.793 | 0.818 | 0.843 |
| fixed | all-MiniLM-L6-v2 | dense | 0.537 | 0.744 | 0.777 | 0.810 |
| fixed | all-MiniLM-L6-v2 | hybrid_rrf | 0.645 | 0.777 | 0.802 | 0.818 |
| fixed | all-MiniLM-L6-v2 | hybrid_weighted | 0.645 | 0.777 | 0.810 | 0.835 |
| sentence | - | sparse | 0.669 | 0.727 | 0.769 | 0.818 |
| sentence | bge-small-en-v1.5 | dense | 0.669 | 0.727 | 0.793 | 0.826 |
| sentence | bge-small-en-v1.5 | hybrid_rrf | 0.678 | 0.769 | 0.818 | 0.835 |
| sentence | bge-small-en-v1.5 | hybrid_weighted | 0.694 | 0.793 | 0.818 | 0.843 |
| sentence | all-MiniLM-L6-v2 | dense | 0.562 | 0.744 | 0.785 | 0.818 |
| sentence | all-MiniLM-L6-v2 | hybrid_rrf | 0.653 | 0.785 | 0.802 | 0.818 |
| sentence | all-MiniLM-L6-v2 | hybrid_weighted | 0.636 | 0.777 | 0.810 | 0.826 |
| paragraph | - | sparse | 0.678 | 0.744 | 0.777 | 0.793 |
| paragraph | bge-small-en-v1.5 | dense | 0.620 | 0.711 | 0.744 | 0.785 |
| paragraph | bge-small-en-v1.5 | hybrid_rrf | 0.694 | 0.752 | 0.785 | 0.835 |
| paragraph | bge-small-en-v1.5 | hybrid_weighted | 0.686 | 0.785 | 0.818 | 0.843 |
| paragraph | all-MiniLM-L6-v2 | dense | 0.512 | 0.711 | 0.785 | 0.810 |
| paragraph | all-MiniLM-L6-v2 | hybrid_rrf | 0.653 | 0.785 | 0.793 | 0.810 |
| paragraph | all-MiniLM-L6-v2 | hybrid_weighted | 0.645 | 0.777 | 0.818 | 0.835 |
