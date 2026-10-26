# Answer scores on the practice set

All 157 questions in `public_evaluation_data.json`; SQuAD-style normalization, best score over each question's reference answers.

| System | EM | F1 | Recall | ROUGE-L |
|---|---|---|---|---|
| closed_book | 0.025 | 0.081 | 0.072 | 0.079 |
| sparse_k5 | 0.510 | 0.591 | 0.591 | 0.589 |
| dense_k5 | 0.522 | 0.593 | 0.590 | 0.593 |
| rrf_k5 | 0.535 | 0.625 | 0.624 | 0.625 |
| weighted_k5 | 0.516 | 0.613 | 0.607 | 0.612 |
| rrf_rerank_k5 | 0.490 | 0.597 | 0.598 | 0.597 |
| weighted_rerank_k5 | 0.497 | 0.596 | 0.598 | 0.596 |
| rrf_rerank_k3 | 0.516 | 0.611 | 0.613 | 0.611 |
| rrf_rerank_k10 | 0.503 | 0.609 | 0.608 | 0.609 |
| sent_rrf_rerank_k5 | 0.497 | 0.608 | 0.610 | 0.608 |
| para_rrf_rerank_k5 | 0.510 | 0.623 | 0.622 | 0.622 |
