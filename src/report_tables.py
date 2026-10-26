"""Extra tables for the report's data and analysis sections, written to results/report_tables.md.

  1. knowledge resource size per source group (documents, words, tokens of the bge-small WordPiece tokenizer)
  2. practice-set F1 per question topic, for the main systems
  3. retrieval vs closed-book, question by question (same reader, same prompt)
  4. sparse / dense / hybrid retrieval by question topic and by answer type (answer recall@5)
  5. example outputs of several systems on the same questions

Topics are assigned from the question text only, with the keyword rules in topic() (first match wins).
Usage:  python -m src.report_tables [--no-tokens]
"""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from .eval_answers import score_question

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "hw2-public/public_evaluation_data.json"

GROUPS = {
    "CMOA collection records": ["cmoa"],
    "Wikipedia": ["wikipedia"],
    "Events (pittsburgh.events, Downtown, CMU, venues, PPG, festivals)": [
        "pittsburgh_events", "downtown_feed", "downtown", "cmu_ical", "cmu_events", "venues", "venues2", "ppg",
        "anthrocon", "pvgp", "filmpittsburgh", "reelq", "fringe"],
    "Visit Pittsburgh": ["visitpittsburgh"],
    "Music, theater, museums": [
        "carnegiemuseums", "opera", "trustarts", "symphony", "museums_misc", "frick", "theaters", "contemporarycraft",
        "glasscenter", "silvereye", "soldiers_sailors", "aviary", "heinz", "public_art", "augustwilsonhouse"],
    "History and neighborhoods": [
        "phlf", "riversofsteel", "brookline", "squirrelhill_history", "lawrenceville_history", "stripdistrict"],
    "CMU (about, news, buggy, calendar, archives)": ["cmu", "cmu_news", "cmu_buggy", "cmu_calendar",
                                                    "cmu_oral_history"],
    "Sports (pro + college, APIs and sites)": [
        "steelers", "pirates", "penguins", "mlb", "nhl", "espn", "pitt", "rmu", "duquesne", "chatham",
        "cmu_athletics"],
    "Food festivals": ["food"],
    "City / county documents, open data (hand-saved PDFs, HTML)": ["manual", "allegheny", "wprdc"],
}

TOPICS = [
    ("CMOA collection", r"carnegie museum of art (list|record|credit)|accession|credit line|painting|acquire"),
    ("City government & taxes", r"\btax|budget|millage|ordinance|city of pittsburgh"),
    ("Sports", r"steelers|pirates|penguins|basketball|football|hockey|baseball|soccer|\bgame|opponent|season|"
               r"roster|coach|panthers|dukes|colonials|athletic|stadium|arena|strength of schedule"),
    ("CMU", r"carnegie mellon|\bcmu\b|tartan|scotty|kiltie|buggy"),
    ("Food & dining", r"restaurant|food|cuisine|bakery|coffee|pizza|chocolate|whiskey|dining|taco|pickle|steakhouse|eat"),
    ("Events & performances", r"concert|perform|event|festival|show|scheduled|weekly|ticket|open mic|production|"
                              r"\b20(26|27)\b|october|november|december|january|february|march|april"),
    ("History & general", r""),
]


def topic(question):
    for name, pattern in TOPICS:
        if re.search(pattern, question, re.I):
            return name


def answer_type(refs):
    if min(len(r.split()) for r in refs) > 6:
        return "long (> 6 words)"
    return "number / date" if any(re.search(r"\d", r) for r in refs) else "name / phrase"


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def corpus_table(count_tokens):
    tok = None
    if count_tokens:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained("BAAI/bge-small-en-v1.5")
    source_group = {s: g for g, ss in GROUPS.items() for s in ss}
    docs, words, tokens = Counter(), Counter(), Counter()
    batch = []

    def flush():
        if batch:
            for g, ids in zip([b[0] for b in batch], tok([b[1] for b in batch], add_special_tokens=False)["input_ids"]):
                tokens[g] += len(ids)
            batch.clear()

    for line in open(ROOT / "data/corpus.jsonl"):
        d = json.loads(line)
        g = source_group.get(d["source"], "Other")
        docs[g] += 1
        words[g] += len(d["text"].split())
        if tok:
            batch.append((g, d["text"]))
            if len(batch) == 256:
                flush()
    if tok:
        flush()
    rows = [(g, f"{docs[g]:,}", f"{words[g]:,}", f"{tokens[g]:,}" if tok else "–")
            for g in sorted(docs, key=lambda g: -words[g])]
    rows.append(("**Total**", f"{sum(docs.values()):,}", f"{sum(words.values()):,}",
                 f"{sum(tokens.values()):,}" if tok else "–"))
    return table(["Source group", "Documents", "Words", "Tokens (bge WordPiece)"], rows)


def load(path):
    return json.load(open(ROOT / path))


SYSTEMS = {
    "Qwen closed-book": "outputs/dev_qwen7b/closed_book/answers.json",
    "Qwen sparse k5": "outputs/dev_qwen7b/sparse_k5/answers.json",
    "Qwen dense k5": "outputs/dev_qwen7b/dense_k5/answers.json",
    "Qwen RRF k5": "outputs/dev_qwen7b/rrf_k5/answers.json",
    "Qwen weighted k5": "outputs/dev_qwen7b/weighted_k5/answers.json",
    "Gemma closed-book": "outputs/gemma27b/closed_book/answers.json",
    "Gemma RRF k5 (base)": "outputs/gemma27b/rrf_k5/answers.json",
    "Gemma RRF k5 G (short)": "outputs/prompts2_gemma27b/practice/G/answers.json",
    "Gemma RRF k5 LG (sentence)": "outputs/prompts2_gemma27b/practice/LG_fixed/answers.json",
    "Gemma router": "outputs/routed_gemma27b/practice/llm/answers.json",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-tokens", action="store_true", help="skip the (slow) token count")
    args = ap.parse_args()

    qs = json.load(open(QUESTIONS))
    ids = [q["id"] for q in qs]
    refs = {q["id"]: q["answers"] for q in qs}
    text = {q["id"]: q["question"] for q in qs}
    top = {i: topic(text[i]) for i in ids}
    atype = {i: answer_type(refs[i]) for i in ids}
    answers = {name: load(p) for name, p in SYSTEMS.items()}
    f1 = {name: {i: score_question(a.get(i, ""), refs[i])["f1"] for i in ids} for name, a in answers.items()}
    topics = [t for t, _ in TOPICS if any(top[i] == t for i in ids)]
    out = ["# Report tables (practice set: public_evaluation_data.json, 157 questions)", ""]

    out += ["## 1. Knowledge resource by source group", "", corpus_table(not args.no_tokens), ""]

    # 2. F1 per topic
    cols = ["Gemma closed-book", "Qwen RRF k5", "Gemma RRF k5 (base)", "Gemma RRF k5 G (short)",
            "Gemma RRF k5 LG (sentence)", "Gemma router"]
    rows = []
    for t in topics + ["All"]:
        s = [i for i in ids if t == "All" or top[i] == t]
        n_long = sum(atype[i].startswith("long") for i in s)
        rows.append([t, len(s), n_long] + [f"{sum(f1[c][i] for i in s) / len(s):.3f}" for c in cols])
    out += ["## 2. F1 by question topic", "",
            "Topic = first matching keyword rule on the question text (src/report_tables.py TOPICS).", "",
            table(["Topic", "n", "long refs"] + cols, rows), ""]

    # 3. retrieval vs closed-book per question (Gemma, base prompt)
    out += ["## 3. Retrieval vs closed-book, per question (same reader and prompt)", ""]
    for reader, closed, rag in [("Gemma-3-27B", "Gemma closed-book", "Gemma RRF k5 (base)"),
                                ("Qwen2.5-7B", "Qwen closed-book", "Qwen RRF k5")]:
        rows = []
        for t in topics + ["All"]:
            s = [i for i in ids if t == "All" or top[i] == t]
            d = [f1[rag][i] - f1[closed][i] for i in s]
            rows.append([t, len(s), sum(x > 1e-9 for x in d), sum(abs(x) <= 1e-9 for x in d),
                         sum(x < -1e-9 for x in d), f"{sum(f1[closed][i] for i in s) / len(s):.3f}",
                         f"{sum(f1[rag][i] for i in s) / len(s):.3f}"])
        out += [f"**{reader}** (base prompt; closed-book vs fixed chunks + RRF k=5)", "",
                table(["Topic", "n", "RAG better", "tie", "closed-book better", "F1 closed", "F1 RAG"], rows), ""]
    worse = [i for i in ids if f1["Gemma closed-book"][i] - f1["Gemma RRF k5 (base)"][i] > 1e-9]
    out += ["Questions where closed-book Gemma beats RAG Gemma:", "",
            table(["id", "Topic", "Question", "Reference", "Closed-book", "RAG"],
                  [[i, top[i], text[i], refs[i][0], answers["Gemma closed-book"][i],
                    answers["Gemma RRF k5 (base)"][i]] for i in worse]), ""]

    # 4. sparse / dense / hybrid
    rank = defaultdict(dict)
    for line in open(ROOT / "results/retrieval_eval_per_question.jsonl"):
        r = json.loads(line)
        if r["chunking"] == "fixed" and r["model"] == "bge-small-en-v1.5":
            rank[r["method"]][r["id"]] = r["rank"]
    methods = ["sparse", "dense", "hybrid_rrf", "hybrid_weighted"]
    scored = sorted(rank["sparse"], key=int)
    hit = lambda m, i: rank[m][i] is not None and rank[m][i] <= 5
    out += ["## 4. Sparse / dense / hybrid by question type", "",
            "Answer recall@5, fixed chunks, bge-small, on the 121 questions with a short reference (≤ 6 words).", ""]
    for name, key in [("topic", top), ("answer type", atype)]:
        rows = []
        for g in sorted({key[i] for i in scored}) + ["All"]:
            s = [i for i in scored if g == "All" or key[i] == g]
            only_s = sum(hit("sparse", i) and not hit("dense", i) for i in s)
            only_d = sum(hit("dense", i) and not hit("sparse", i) for i in s)
            rows.append([g, len(s)] + [f"{sum(hit(m, i) for i in s) / len(s):.3f}" for m in methods] + [only_s, only_d])
        out += [f"By {name}:", "",
                table([name.capitalize(), "n", "sparse", "dense", "RRF", "weighted", "only sparse finds",
                       "only dense finds"], rows), ""]
    # end-to-end F1 for the same split
    e2e = ["Qwen sparse k5", "Qwen dense k5", "Qwen RRF k5", "Qwen weighted k5"]
    rows = []
    for g in sorted(set(atype.values())) + ["All"]:
        s = [i for i in ids if g == "All" or atype[i] == g]
        rows.append([g, len(s)] + [f"{sum(f1[c][i] for i in s) / len(s):.3f}" for c in e2e])
    out += ["End-to-end F1 (Qwen2.5-7B, fixed chunks, k=5) by answer type, all 157 questions:", "",
            table(["Answer type", "n"] + e2e, rows), ""]
    only = lambda a, b: [i for i in scored if hit(a, i) and not hit(b, i)]
    out += ["Questions found in the top 5 by only one of sparse / dense:", "",
            table(["Found only by", "id", "Topic", "Question", "Reference"],
                  [[m, i, top[i], text[i], refs[i][0]] for m, o in [("sparse", "dense"), ("dense", "sparse")]
                   for i in only(m, o)]), ""]

    # 5. example outputs: the same questions under several systems, picked by rule
    show = ["Gemma closed-book", "Qwen RRF k5", "Gemma RRF k5 G (short)", "Gemma RRF k5 LG (sentence)",
            "Gemma router"]
    G, LG, C = f1["Gemma RRF k5 G (short)"], f1["Gemma RRF k5 LG (sentence)"], f1["Gemma closed-book"]
    pick = {
        "retrieval fixes closed-book": [i for i in ids if G[i] == 1 and C[i] == 0],
        "short answer wins": [i for i in ids if G[i] - LG[i] >= 0.6],
        "sentence answer wins": [i for i in ids if LG[i] - G[i] >= 0.3],
        "Gemma beats Qwen": [i for i in ids if G[i] - f1["Qwen RRF k5"][i] >= 0.8],
        "all systems fail": [i for i in ids if max(f1[c][i] for c in show) == 0],
    }
    rows, used = [], set()
    for why, cand in pick.items():
        for i in [i for i in cand if i not in used][:2]:  # first two unused questions by id
            used.add(i)
            rows.append([why, i, text[i], refs[i][0]] + [f"{answers[c][i]} ({f1[c][i]:.2f})" for c in show])
    out += ["## 5. Example outputs (F1 in brackets)", "",
            "Picked by rule: first two questions (by id) in each case, each question shown once. Counts per case: "
            + ", ".join(f"{k} {len(v)}" for k, v in pick.items()) + ".", "",
            table(["Case", "id", "Question", "Reference"] + show, rows), ""]

    path = ROOT / "results/report_tables.md"
    path.write_text("\n".join(out))
    print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
