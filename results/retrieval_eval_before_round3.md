# Retrieval answer recall@k on the practice set

Scored on 121 of 157 questions in `public_evaluation_data.json` (those with a reference answer of <= 6 words). A question counts as found if any reference answer appears in the top-k chunks.

| Chunking | Embedding model | Method | R@1 | R@3 | R@5 | R@10 |
|---|---|---|---|---|---|---|
| fixed | - | sparse | 0.645 | 0.752 | 0.769 | 0.793 |
| fixed | bge-small-en-v1.5 | dense | 0.595 | 0.760 | 0.793 | 0.835 |
| fixed | bge-small-en-v1.5 | hybrid_rrf | 0.661 | 0.785 | 0.818 | 0.826 |
| fixed | bge-small-en-v1.5 | hybrid_weighted | 0.678 | 0.802 | 0.810 | 0.851 |
| fixed | all-MiniLM-L6-v2 | dense | 0.545 | 0.744 | 0.777 | 0.810 |
| fixed | all-MiniLM-L6-v2 | hybrid_rrf | 0.661 | 0.769 | 0.802 | 0.826 |
| fixed | all-MiniLM-L6-v2 | hybrid_weighted | 0.653 | 0.777 | 0.810 | 0.826 |
| sentence | - | sparse | 0.678 | 0.736 | 0.752 | 0.802 |
| sentence | bge-small-en-v1.5 | dense | 0.661 | 0.736 | 0.793 | 0.826 |
| sentence | bge-small-en-v1.5 | hybrid_rrf | 0.686 | 0.793 | 0.810 | 0.826 |
| sentence | bge-small-en-v1.5 | hybrid_weighted | 0.686 | 0.793 | 0.818 | 0.843 |
| sentence | all-MiniLM-L6-v2 | dense | 0.562 | 0.752 | 0.785 | 0.818 |
| sentence | all-MiniLM-L6-v2 | hybrid_rrf | 0.661 | 0.785 | 0.810 | 0.835 |
| sentence | all-MiniLM-L6-v2 | hybrid_weighted | 0.628 | 0.777 | 0.802 | 0.826 |
| paragraph | - | sparse | 0.678 | 0.752 | 0.769 | 0.810 |
| paragraph | bge-small-en-v1.5 | dense | 0.620 | 0.719 | 0.752 | 0.785 |
| paragraph | bge-small-en-v1.5 | hybrid_rrf | 0.694 | 0.752 | 0.777 | 0.826 |
| paragraph | bge-small-en-v1.5 | hybrid_weighted | 0.686 | 0.785 | 0.810 | 0.843 |
| paragraph | all-MiniLM-L6-v2 | dense | 0.521 | 0.719 | 0.785 | 0.810 |
| paragraph | all-MiniLM-L6-v2 | hybrid_rrf | 0.661 | 0.785 | 0.802 | 0.826 |
| paragraph | all-MiniLM-L6-v2 | hybrid_weighted | 0.653 | 0.785 | 0.835 | 0.835 |
