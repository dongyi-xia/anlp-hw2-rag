# RAG for Pittsburgh and CMU questions (11-711 ANLP, HW2)

An end-to-end retrieval-augmented question answering system for factual questions about Pittsburgh and
Carnegie Mellon University. Everything (crawling, cleaning, chunking, sparse / dense / hybrid retrieval,
reranking, prompting, scoring) is written by hand on top of basic libraries; no LangChain, LlamaIndex or other
RAG framework is used.

**Final system:** 36,142 documents → 68,210 fixed-size chunks → hybrid retrieval (BM25 + `BAAI/bge-small-en-v1.5`
in FAISS, fused with Reciprocal Rank Fusion), top 5 chunks → `google/gemma-3-27b-it` reader (vLLM, greedy).

| Leaderboard submission (150 questions) | Total | F1 | Recall | ROUGE | LLM judge |
|---|---|---|---|---|---|
| Short answers (prompt `base`) | 38.62 | 37.19 | 32.51 | 31.28 | 3.14 |
| **One-sentence answers, never refuse (prompt `LG`)** | **52.24** | 42.21 | **66.00** | 37.58 | **3.53** |
| Per-question length chosen by Gemma (router) | 47.08 | **44.97** | 45.11 | **39.56** | 3.35 |

On the 157-question practice set (`public_evaluation_data.json`) the best short-answer system reaches F1 0.664
(rules router) / 0.653 (prompt `G`); closed-book Gemma reaches 0.174. Full results and analysis are in the report.

## Repository layout

```
src/
  data/            knowledge resource: collectors and cleaning
    seeds.py         crawl seeds (start URLs, allowed URL prefixes, page budgets)
    crawl.py         polite breadth-first crawler (robots.txt, crawl delay), HTML + linked PDFs
    wikipedia.py     Wikipedia articles via the MediaWiki API (core list + one hop from hub articles)
    structured.py    CMOA collection CSV, NHL / MLB / ESPN APIs, CMU iCal and Downtown event feeds,
                     millage rates, WPRDC open data, CMU academic calendar -> one sentence per record
    sidearm.py       college athletics schedules (one sentence per game)
    local_files.py   hand-saved PDFs / HTML (OCR for scanned pages, header/footer removal)
    build_corpus.py  merge, clean, deduplicate -> data/corpus.jsonl
    coverage.py      sanity check: are short reference answers present anywhere in the corpus?
  chunking.py      fixed / sentence / paragraph chunking -> data/chunks/*.jsonl
  retrieval/
    sparse.py        BM25 (bm25s, stemming, stopwords)
    dense.py         sentence-transformers embeddings + exact FAISS IndexFlatIP
    emb_cache.py     embedding cache keyed by chunk-text hash
    hybrid.py        Reciprocal Rank Fusion and weighted (min-max) fusion
    rerank.py        cross-encoder reranking (BAAI/bge-reranker-base)
    search.py        build / query the indexes
  eval_retrieval.py answer recall@k for every chunking x embedder x method
  generate.py      retrieval + LLM answer generation (vLLM), prompt variants, closed-book baseline
  eval_answers.py  SQuAD-style EM / F1 / recall / ROUGE-L on the practice set
  route_answers.py choose the short or the sentence answer per question (rules or LLM router)
  make_system_outputs.py build the test-set submission folder and zip
  report_tables.py extra tables for the report -> results/report_tables.md
babel/             Slurm scripts used on CMU's Babel cluster (GPU jobs)
results/           retrieval and answer evaluation tables
outputs/           generated answers (answers.json, config.json; details.jsonl with retrieved chunks is not committed)
submissions/       leaderboard submission files
report/            report source (ACL template) and report.pdf
```

## Setup

Laptop part (data, chunking, retrieval, scoring):

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Questions: clone the course handout repo into `hw2-public/` (it provides `public_evaluation_data.json` and
`leaderboard_queries.json`; it is not committed here). The knowledge resource in `data/` (1.8 GB with indexes) is
not committed either; step 1 below rebuilds it.

GPU part (answer generation): a Python 3.12 environment with `vllm==0.32.0` plus the retrieval packages above
(`babel/setup_env.sbatch` builds it on Babel). Gemma-3-27B needs about 2 x 48 GB GPUs (`--tp 2`) and a Hugging
Face token with the Gemma licence accepted (`HF_TOKEN_PATH`); Qwen2.5-7B fits on one GPU.

## How to run

**1. Build the knowledge resource** (output: `data/docs/*.jsonl`, then `data/corpus.jsonl`)

```bash
.venv/bin/python -m src.data.crawl              # all crawl seeds (or name some: crawl visitpittsburgh cmu)
.venv/bin/python -m src.data.wikipedia
.venv/bin/python -m src.data.structured
.venv/bin/python -m src.data.local_files        # files saved by hand into data/raw/manual/
.venv/bin/python -m src.data.build_corpus
```

Some sites block scripts (pittsburghpa.gov, Heinz History Center, Britannica, PPG Paints Arena); their pages were
saved by hand into `data/raw/manual/`.

**2. Chunk and index**

```bash
.venv/bin/python -m src.chunking
.venv/bin/python -m src.retrieval.search build --chunks fixed --model BAAI/bge-small-en-v1.5
.venv/bin/python -m src.retrieval.search query --chunks fixed --method hybrid_rrf "When did the Duquesne Incline open?"
```

**3. Evaluate retrieval** (answer recall@k on the practice set)

```bash
.venv/bin/python -m src.eval_retrieval
.venv/bin/python -m src.eval_retrieval --rerank BAAI/bge-reranker-base
```

**4. Generate answers** (GPU). A config is `name=chunking:method:k[:rerank][@prompt]` or `name=closed`:

```bash
python -m src.generate --questions hw2-public/public_evaluation_data.json --out outputs/gemma27b \
    --model google/gemma-3-27b-it --tp 2 --max-tokens 64 \
    --config G=fixed:hybrid_rrf:5@G --config LG=fixed:hybrid_rrf:5@LG \
    --config route=closed@Q --config closed_book=closed
```

Prompt variants (`src/generate.py`): `base` short answer; `G` short answer, never refuse (a remaining refusal is
replaced by a closed-book guess); `LG` one 8-20 word sentence, never refuse; `MG` 3-10 word phrase; `XG` one or two
sentences of 20-35 words; `A` length
rule; `B` format rules; `C` few-shot examples; `D` retry on refusal; `Q` classify the question as SHORT / LONG.

**5. Score and route**

```bash
.venv/bin/python -m src.eval_answers outputs/gemma27b/*/answers.json
.venv/bin/python -m src.route_answers --short outputs/gemma27b/G/answers.json --long outputs/gemma27b/LG/answers.json \
    --questions hw2-public/public_evaluation_data.json --router llm \
    --labels outputs/gemma27b/route/answers.json --out outputs/gemma27b/routed
```

**6. Test-set outputs.** Put the test questions at `hw2-public/test_questions.json`, run `babel/run_test.sbatch`
(LG, G and the router labels), then build and check the submission folder and zip:

```bash
.venv/bin/python -m src.make_system_outputs --questions hw2-public/test_questions.json
```

For a late-day test set, pass the questions file and an output folder to the job, then to the builder. The submitted
outputs come from the day-3 test set:

```bash
sbatch --export=ALL,Q=test_set_day_3.json,OUT=outputs/test_day3_gemma27b babel/run_test.sbatch
.venv/bin/python -m src.make_system_outputs --questions hw2-public/test_set_day_3.json --run outputs/test_day3_gemma27b
```

`system_output_1.json` = `LG` (one sentence), `system_output_2.json` = Gemma-routed, `system_output_3.json` = `G`
(short); no `andrewid` field.

## Models and libraries

Models (all open, on Hugging Face, released before 2026, ≤ 32B parameters): `google/gemma-3-27b-it` (reader),
`Qwen/Qwen2.5-7B-Instruct` (reader baseline), `BAAI/bge-small-en-v1.5` (embedder; `bge-base`, `bge-large` and
`sentence-transformers/all-MiniLM-L6-v2` compared), `BAAI/bge-reranker-base` (reranker).
Libraries: vLLM, sentence-transformers, FAISS, bm25s, PyStemmer, requests, Beautiful Soup, trafilatura,
pdfplumber, Tesseract / pytesseract, NumPy, PyTorch.

No training data was annotated; the practice set is used only to compare systems.
