"""Answer questions with retrieval-augmented generation (or closed-book, for comparison).

For each system config: retrieve the top-k chunks for every question, then ask an open LLM (served by vLLM)
for a short answer. Several configs run in one job so the LLM is loaded only once; retrieval runs first and its
models are freed before the LLM takes the GPU.

A config is  name=chunking:method:k[:rerank][@prompt]  or  name=closed  (no retrieval), e.g.
    rrf_rerank_k5=fixed:hybrid_rrf:5:rerank    sparse_k5=fixed:sparse:5    closed_book=closed
    rrf_k5_ABC=fixed:hybrid_rrf:5@ABC   (prompt variant letters, see system_prompt; default "base")

Usage (on a GPU node):
    python -m src.generate --questions hw2-public/public_evaluation_data.json --out outputs/dev \
        --config rrf_rerank_k5=fixed:hybrid_rrf:5:rerank --config closed_book=closed [--limit 10]
Output per config, in <out>/<name>/:
    answers.json   {"<id>": "<answer>", ...}  (the submission format)
    details.jsonl  question, retrieved chunk ids/titles/urls, raw model output
    config.json    the settings used
"""
import argparse
import gc
import json
import re
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = "Qwen/Qwen2.5-7B-Instruct"

SYSTEM_RAG = (
    "You answer factual questions about Pittsburgh and Carnegie Mellon University (CMU) using the provided context. "
    "Reply with only the answer: a short name, date, number, or phrase. Do not write a full sentence and do not "
    "explain. If the context does not contain the answer, give your best guess anyway; never reply that you don't know."
)

# Prompt variants (selected with name=...@VARIANT in a config). Letters combine:
#   A  answer length depends on the question: a short phrase for a specific fact, one short sentence to describe
#   B  formatting rules (dates, times, names, units)
#   C  four worked examples (written by us on topics not in the practice or leaderboard questions)
#   D  if the answer is still a refusal ("don't know", "not specified"), ask once more for a best guess
#   L  always one complete sentence that restates the question's key words (for longer reference answers)
#   M  a medium phrase: the exact answer plus the few words that make it complete
#   X  a longer answer: one or two sentences of about 20 to 35 words (exact answer first, then key details)
#   G  never refuse; an answer that is still a refusal is replaced by a closed-book best guess
#   Q  no answer: classify the question as SHORT (a single fact) or LONG (needs a descriptive sentence); used to
#      route each question to the short (G) or the sentence (LG) answer, see src/route_answers.py
INTRO = ("You answer factual questions about Pittsburgh and Carnegie Mellon University (CMU) using the provided "
         "context.")
INTRO_CLOSED = "You answer factual questions about Pittsburgh and Carnegie Mellon University (CMU)."
RULE_SENTENCE = (
    "Reply with one complete sentence of about 8 to 20 words that answers the question directly. Reuse the key words "
    "of the question and include the exact answer as written in the context (for example, for \"In what year was the "
    "Allegheny Observatory's current building dedicated?\" reply \"The Allegheny Observatory's current building was "
    "dedicated in 1912.\"). Do not add other facts and do not explain your reasoning."
)
RULE_PHRASE = (
    "Reply with a short phrase of about 3 to 10 words: the exact answer as written in the context plus the few key "
    "words that make it complete (for example \"dedicated in 1912\" or \"designed by Henry Hobson Richardson\"). "
    "Do not write a full sentence and do not explain."
)
RULE_LONG = (
    "Reply with one or two complete sentences of about 20 to 35 words in total. Start with a sentence that reuses the "
    "key words of the question and gives the exact answer as written in the context, then add the most relevant "
    "details from the context that support or complete it (for example, for \"What is the Fort Pitt Block House known "
    "for?\" reply \"The Fort Pitt Block House is known as the oldest authenticated structure in Western Pennsylvania. "
    "It was built in 1764 as a redoubt of Fort Pitt and stands in Point State Park.\"). Do not explain your reasoning."
)
RULE_NEVER = ("Never say that the answer is not found, not specified, not available, or unknown. If the context "
              "does not contain it, give the most likely answer anyway.")
RULE_LENGTH = (
    "Match the answer length to the question. If the question asks for a specific fact (a name, title, date, time, "
    "number, place, or yes/no), reply with only that fact as a short phrase. If the question asks you to describe or "
    "explain something (for example what kind of place it is, what it offers, why it matters, or what happened), "
    "reply with one short sentence of about 10 to 20 words. Do not explain your reasoning."
)
RULE_FORMAT = (
    "Answer exactly what is asked, using the wording of the context. Write dates like \"May 20, 1877\" without the "
    "weekday. Write times like \"7 PM\" or \"7:30 PM\". Give names in full as written in the context, without an "
    "added state or country. For counts, include the unit (for example \"7 days\")."
)
ROUTER = (
    "You decide how long the answer to a question about Pittsburgh or Carnegie Mellon University should be. Reply "
    "SHORT if the question asks for a single specific fact that a few words can give: a name, title, date, time, year, "
    "number, price, place, or yes/no. Reply LONG if a good answer needs a descriptive phrase or sentence: for example "
    "what something is or is known for, what it offers or features, how or why something happens, or a list of "
    "several items. Reply with only the word SHORT or LONG."
)
RULE_GUESS = "If the context does not contain the answer, give your best guess anyway; never reply that you don't know."
EXAMPLES = [
    ("[1] Allegheny Observatory\nThe Allegheny Observatory is an astronomical research institution of the University "
     "of Pittsburgh. Its current building in Riverview Park was dedicated in 1912.",
     "In what year was the Allegheny Observatory's current building dedicated?", "1912"),
    ("[1] Allegheny County Courthouse\nThe Allegheny County Courthouse, completed in 1888, was designed by the "
     "architect Henry Hobson Richardson in the Richardsonian Romanesque style.",
     "Who designed the Allegheny County Courthouse?", "Henry Hobson Richardson"),
    ("[1] Fort Pitt Block House\nBuilt in 1764 as a redoubt of Fort Pitt, the Block House in Point State Park is the "
     "oldest authenticated structure in Western Pennsylvania. It is open to visitors free of charge.",
     "What is the Fort Pitt Block House known for?",
     "Built in 1764, it is the oldest authenticated structure in Western Pennsylvania"),
    ("[1] Kennywood\nKennywood is an amusement park in West Mifflin, Pennsylvania, that opened in 1898 as a trolley "
     "park. It is known for its historic wooden roller coasters such as the Jack Rabbit and the Thunderbolt.",
     "What kind of attraction is Kennywood?",
     "An amusement park in West Mifflin, opened in 1898, known for historic wooden roller coasters"),
]
REFUSAL = re.compile(r"\b(don'?t know|do not know|not (specified|mentioned|provided|stated|available|listed|"
                     r"found|given)|unknown|no information|cannot|can'?t|unclear|n/?a|"
                     r"(does|do) not (contain|provide|mention|include|specify|list|say))\b", re.I)
RETRY = "Please give your single best guess as a short answer, based on the context."


def system_prompt(variant, closed=False):
    if variant == "Q":
        return ROUTER
    if variant == "base":
        return SYSTEM_CLOSED if closed else SYSTEM_RAG
    parts = [INTRO_CLOSED if closed else INTRO]
    if "A" in variant:
        parts.append(RULE_LENGTH)
    elif "L" in variant:
        parts.append(RULE_SENTENCE)
    elif "M" in variant:
        parts.append(RULE_PHRASE)
    elif "X" in variant:
        parts.append(RULE_LONG)
    else:
        parts.append("Reply with only the answer: a short name, date, number, or phrase. Do not explain.")
    if "B" in variant:
        parts.append(RULE_FORMAT)
    parts.append(RULE_NEVER if "G" in variant else RULE_GUESS)
    text = " ".join(parts)
    # the closed-book prompt has no context to quote from
    return text.replace(" as written in the context", "").replace(" from the context", "").replace("If the context does not contain it, ", "If unsure, ") \
        if closed else text


SYSTEM_CLOSED = (
    "You answer factual questions about Pittsburgh and Carnegie Mellon University (CMU). "
    "Reply with only the answer: a short name, date, number, or phrase. Do not write a full sentence and do not "
    "explain. If you are not sure, give your best guess anyway; never reply that you don't know."
)


def parse_config(spec):
    name, _, body = spec.partition("=")
    body, _, variant = body.partition("@")
    variant = variant or "base"
    if body == "closed":
        return {"name": name, "closed_book": True, "prompt": variant}
    parts = body.split(":")
    return {"name": name, "closed_book": False, "chunking": parts[0], "method": parts[1], "k": int(parts[2]),
            "rerank": len(parts) > 3 and parts[3] == "rerank", "prompt": variant}


def load_questions(path, limit=None):
    data = json.load(open(path))
    qs = [{"id": str(ex["id"]), "question": ex["question"]} for ex in data]
    return qs[:limit] if limit else qs


def retrieve_all(questions, configs, embed_model):
    """Fill config['contexts'] (one list of chunks per question) for every retrieval config."""
    import torch
    from .retrieval.rerank import Reranker
    from .retrieval.search import Searcher

    need_rerank = any(c.get("rerank") for c in configs)
    reranker = Reranker() if need_rerank else None
    for chunking in sorted({c["chunking"] for c in configs if not c["closed_book"]}):
        t = time.time()
        searcher = Searcher(chunking, embed_model, reranker)
        for c in configs:
            if c["closed_book"] or c["chunking"] != chunking:
                continue
            c["contexts"] = [searcher.search(q["question"], c["method"], c["k"], rerank=c["rerank"]) for q in questions]
            print(f"retrieved for {c['name']} ({time.time() - t:.0f}s so far)", flush=True)
        del searcher
        gc.collect()
    del reranker
    gc.collect()
    torch.cuda.empty_cache()


def build_messages(question, chunks, today, variant="base"):
    if chunks is None:
        user = f"Today's date: {today}\n\nQuestion: {question}\nAnswer:"
        return [{"role": "system", "content": system_prompt(variant, closed=True)}, {"role": "user", "content": user}]
    messages = [{"role": "system", "content": system_prompt(variant)}]
    if "C" in variant:
        for ctx, q, a in EXAMPLES:
            messages.append({"role": "user", "content": f"Today's date: {today}\n\nContext:\n{ctx}\n\nQuestion: {q}\nAnswer:"})
            messages.append({"role": "assistant", "content": a})
    ctx = "\n\n".join(f"[{i}] {c.get('title', '')}\n{c['text']}" for i, c in enumerate(chunks, start=1))
    messages.append({"role": "user", "content": f"Today's date: {today}\n\nContext:\n{ctx}\n\nQuestion: {question}\nAnswer:"})
    return messages


def clean(raw):
    """Keep the first line, drop an 'Answer:' prefix, surrounding quotes and a trailing period."""
    s = raw.strip().split("\n")[0].strip()
    s = re.sub(r"^(final\s+)?answer\s*:\s*", "", s, flags=re.I)
    s = s.strip().strip('"“”\'`*').strip()
    if s.endswith(".") and not re.search(r"\b[A-Z][a-z]{0,3}\.$|\.\w\.$", s):
        s = s[:-1]
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default="hw2-public/public_evaluation_data.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", action="append", required=True, help="name=chunking:method:k[:rerank] or name=closed")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--embed-model", default="BAAI/bge-small-en-v1.5")
    ap.add_argument("--today", default="October 24, 2026")
    ap.add_argument("--limit", type=int, help="only the first N questions (for a quick test)")
    ap.add_argument("--max-tokens", type=int, default=48)  # room for a one-sentence answer (variant A)
    ap.add_argument("--max-model-len", type=int, default=8192)
    ap.add_argument("--tp", type=int, default=1, help="GPUs to split the model over (Gemma-3-27B needs 2 x 48 GB)")
    args = ap.parse_args()

    questions = load_questions(ROOT / args.questions, args.limit)
    configs = [parse_config(s) for s in args.config]
    print(f"{len(questions)} questions, configs: {[c['name'] for c in configs]}", flush=True)
    if any(not c["closed_book"] for c in configs):
        retrieve_all(questions, configs, args.embed_model)

    from vllm import LLM, SamplingParams
    t = time.time()
    # enforce_eager skips torch.compile / CUDA graphs: those need a ninja build tool that Babel nodes don't have,
    # and the speed-up doesn't matter for a few thousand short answers
    # Gemma 3 is also an image model; we send text only, so reserve no memory for images
    extra = {"limit_mm_per_prompt": {"image": 0}} if "gemma-3" in args.model.lower() else {}
    llm = LLM(model=args.model, max_model_len=args.max_model_len, gpu_memory_utilization=0.85, seed=0,
              enforce_eager=True, tensor_parallel_size=args.tp, **extra)
    print(f"loaded {args.model} in {time.time() - t:.0f}s", flush=True)
    params = SamplingParams(temperature=0.0, max_tokens=args.max_tokens)

    convs, owners = [], []
    for c in configs:
        for i, q in enumerate(questions):
            chunks = None if c["closed_book"] else c["contexts"][i]
            convs.append(build_messages(q["question"], chunks, args.today, c["prompt"]))
            owners.append((c, i))
    t = time.time()
    raws = [o.outputs[0].text for o in llm.chat(convs, params, use_tqdm=False)]
    print(f"generated {len(raws)} answers in {time.time() - t:.0f}s", flush=True)

    # variant D: one retry for answers that are still refusals
    retry = [j for j, (c, _) in enumerate(owners) if "D" in c["prompt"] and REFUSAL.search(clean(raws[j]))]
    if retry:
        again = [convs[j] + [{"role": "assistant", "content": raws[j]}, {"role": "user", "content": RETRY}]
                 for j in retry]
        for j, o in zip(retry, llm.chat(again, params, use_tqdm=False)):
            raws[j] = o.outputs[0].text
        print(f"retried {len(retry)} refusals", flush=True)
    # variant G: answers that are still refusals are replaced by a closed-book best guess in the same style
    fallback = [j for j, (c, _) in enumerate(owners)
                if "G" in c["prompt"] and not c["closed_book"] and REFUSAL.search(clean(raws[j]))]
    if fallback:
        closed = [build_messages(questions[owners[j][1]]["question"], None, args.today, owners[j][0]["prompt"])
                  for j in fallback]
        for j, o in zip(fallback, llm.chat(closed, params, use_tqdm=False)):
            raws[j] = o.outputs[0].text
        print(f"closed-book fallback for {len(fallback)} refusals", flush=True)
    retried = set(retry) | set(fallback)

    results = {c["name"]: {} for c in configs}
    details = {c["name"]: [] for c in configs}
    for j, ((c, i), raw) in enumerate(zip(owners, raws)):
        q = questions[i]
        results[c["name"]][q["id"]] = clean(raw)
        d = {"id": q["id"], "question": q["question"], "raw": raw, "answer": clean(raw), "retried": j in retried}
        if not c["closed_book"]:
            d["chunks"] = [{"chunk_id": ch["chunk_id"], "title": ch.get("title"), "url": ch.get("url"),
                            "score": ch["score"]} for ch in c["contexts"][i]]
        details[c["name"]].append(d)

    for c in configs:
        out_dir = ROOT / args.out / c["name"]
        out_dir.mkdir(parents=True, exist_ok=True)
        json.dump(results[c["name"]], open(out_dir / "answers.json", "w"), indent=2, ensure_ascii=False)
        with open(out_dir / "details.jsonl", "w") as f:
            for d in details[c["name"]]:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        settings = {k: v for k, v in c.items() if k != "contexts"}
        settings.update(model=args.model, embed_model=args.embed_model, today=args.today, questions=args.questions,
                        n_questions=len(questions), max_tokens=args.max_tokens, temperature=0.0,
                        run_date=str(date.today()))
        json.dump(settings, open(out_dir / "config.json", "w"), indent=2)
        print(f"saved {out_dir.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    main()
