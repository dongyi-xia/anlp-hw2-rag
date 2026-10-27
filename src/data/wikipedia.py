"""Fetch Wikipedia articles about Pittsburgh / CMU through the MediaWiki API.

We start from hand-picked core articles and expand one hop through the links of
"hub" articles (Pittsburgh, its history, museums, sports teams, ...). Linked pages
are kept only if their title looks Pittsburgh/CMU-specific and their text mentions
Pittsburgh, Carnegie Mellon or Allegheny.

Articles are appended to data/docs/wikipedia.jsonl as they arrive, so an interrupted
run can be resumed: titles already in the file are skipped.

Usage:  python -m src.data.wikipedia
"""
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from tqdm import tqdm

from .common import DOCS_DIR, make_doc

API = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "CMU-ANLP-HW2-RAG/1.0 (student course project; python-requests)"}

HUBS = [
    "Pittsburgh", "History of Pittsburgh", "List of museums in Pittsburgh", "Carnegie Mellon University",
    "Culture of Pittsburgh", "List of Pittsburgh neighborhoods", "List of bridges of Pittsburgh",
    "Pittsburgh Steelers", "Pittsburgh Pirates", "Pittsburgh Penguins", "Sports in Pittsburgh",
    "Economy of Pittsburgh", "Timeline of Pittsburgh", "Carnegie Museums of Pittsburgh",
    "List of tallest buildings in Pittsburgh", "Pittsburgh Cultural District", "Strip District, Pittsburgh",
    "History of Carnegie Mellon University",
]
EXTRA = [
    "Pittsburgh Symphony Orchestra", "Pittsburgh Opera", "Pittsburgh Cultural Trust", "Heinz Hall",
    "Benedum Center", "Carnegie Museum of Art", "Carnegie Museum of Natural History", "Andy Warhol Museum",
    "Carnegie Science Center", "Heinz History Center", "The Frick Pittsburgh", "Mattress Factory",
    "Phipps Conservatory and Botanical Gardens", "Pittsburgh Zoo & Aquarium", "Duquesne Incline",
    "Monongahela Incline", "Cathedral of Learning", "PNC Park", "Acrisure Stadium", "PPG Paints Arena",
    "Forbes Field", "Three Rivers Stadium", "Terrible Towel", "Primanti Brothers", "Heinz Field",
    "Picklesburgh", "Anthrocon", "Pittsburgh Marathon", "Three Rivers Arts Festival", "Light Up Night",
    "Pittsburgh Vintage Grand Prix", "Kennywood", "Point State Park", "Fort Pitt", "Fort Duquesne",
    "Whiskey Rebellion", "Homestead strike", "Andrew Carnegie", "Henry Clay Frick", "H. J. Heinz",
    "George Westinghouse", "Andrew Mellon", "Mellon Institute of Industrial Research", "Carnegie Institute of Technology",
    "Robotics Institute", "Navlab", "School of Computer Science (Carnegie Mellon University)",
    "Carnegie Mellon Tartans", "Buggy (event)", "Spring Carnival", "Pittsburgh Panthers",
    "Duquesne Dukes", "Robert Morris Colonials", "Robert Morris Colonials men's basketball", "Chatham University",
    "Point Park University", "Duquesne University", "Carlow University", "Fred Rogers",
    "Mister Rogers' Neighborhood", "Roberto Clemente", "Roberto Clemente Bridge", "Smithfield Street Bridge",
    "Fort Pitt Tunnel", "Fort Pitt Bridge", "USS Requin", "Allegheny River", "Monongahela River", "Ohio River",
    "Wilkes-Barre/Scranton Penguins", "Pittsburgh Riverhounds SC", "Pittsburgh Steelers Hall of Honor",
    "Chuck Noll", "Bill Cowher", "Mike Tomlin", "Mario Lemieux", "Sidney Crosby", "Myron Cope",
    "Highmark Stadium", "Market Square (Pittsburgh)", "Golden Triangle (Pittsburgh)", "Pittsburgh Renaissance",
    "Pennsylvania Main Line Canal", "Allegheny Portage Railroad", "U.S. Steel", "Alcoa", "PPG Industries",
    "Westinghouse Electric Company", "Phipps Conservatory", "Frick Park", "Schenley Park", "Hunt Institute for Botanical Documentation",
    "Powdermill Nature Reserve", "Carnegie Library of Pittsburgh", "Carnegie Music Hall", "Soldiers and Sailors Memorial Hall",
    "Bellefield Bridge", "Boulevard of the Allies", "City-County Building (Pittsburgh)", "Pittsburgh Public Theater",
    "Pittsburgh Ballet Theatre", "August Wilson African American Cultural Center", "Byham Theater", "O'Reilly Theater",
    "International Conference on Machine Learning", "Herbert A. Simon", "Allen Newell", "Randy Pausch",
    "Pittsburgh International Airport", "Port Authority of Allegheny County", "Pittsburgh Regional Transit",
    "Mount Lebanon, Pennsylvania", "Westmoreland Museum of American Art", "Children's Museum of Pittsburgh",
    "Pittsburgh Glass Center", "Senator John Heinz History Center", "Detre Library & Archives",
    "Pennsylvania Railroad Fruit Auction & Sales Building", "Strip District", "Pittsburgh Steel",
    "Pittsburgh Penguins seasons", "List of Pittsburgh Steelers seasons", "List of Pittsburgh Pirates seasons",
]
KEEP_PAT = re.compile(r"Pittsburgh|Carnegie Mellon|Allegheny", re.I)
# a linked article is only fetched if its title looks specific to Pittsburgh / CMU
TITLE_PAT = re.compile(r"Pittsburgh|Carnegie|Allegheny|Mellon|Monongahela|Steelers|Pirates|Penguins|"
                       r"Heinz|Frick|Duquesne|Incline|Tartans|Panthers", re.I)
OUT_PATH = DOCS_DIR / "wikipedia.jsonl"
PAUSE = 0.5  # seconds between article requests (single thread), to stay under the rate limit


def api(params, retries=6):
    """Call the API patiently: on HTTP 429 / errors, wait (honoring Retry-After) and try again."""
    params = {"format": "json", "formatversion": 2, **params}
    for attempt in range(retries):
        wait = min(5 * 2 ** attempt, 60)
        try:
            resp = requests.get(API, params=params, headers=HEADERS, timeout=30)
            if resp.status_code == 200:
                d = resp.json()
                if "query" in d:
                    return d
            elif resp.status_code == 429 and resp.headers.get("Retry-After", "").isdigit():
                wait = max(wait, int(resp.headers["Retry-After"]))
        except (requests.RequestException, ValueError):
            pass
        time.sleep(wait)
    raise RuntimeError(f"Wikipedia API failed for {params.get('titles')}")


def links_of(title):
    out, cont = [], {}
    try:
        return _links(title, out, cont)
    except RuntimeError:
        return out


def _links(title, out, cont):
    while True:
        d = api({"action": "query", "prop": "links", "titles": title, "plnamespace": 0,
                 "pllimit": "max", "redirects": 1, **cont})
        for p in d["query"]["pages"]:
            out += [l["title"] for l in p.get("links", [])]
        if "continue" not in d:
            return out
        cont = d["continue"]


def fetch(title):
    """Return (status, doc): status is "ok", "missing" (no such article) or "failed" (gave up)."""
    try:
        d = api({"action": "query", "prop": "extracts|info", "explaintext": 1, "titles": title,
                 "redirects": 1, "inprop": "url"})
    except RuntimeError:
        return "failed", None
    finally:
        time.sleep(PAUSE)
    p = d["query"]["pages"][0]
    if p.get("missing") or not p.get("extract"):
        return "missing", None
    return "ok", make_doc("wikipedia", p["fullurl"], p["title"], p["extract"])


def strip_tail(text):
    # drop reference-ish sections at the end of the article
    return re.split(r"\n=+ (See also|References|Notes|External links|Further reading) =+\n", text)[0]


def main():
    core = list(dict.fromkeys(HUBS + EXTRA))
    linked = set()
    with ThreadPoolExecutor(2) as pool:
        for ls in tqdm(pool.map(links_of, HUBS), total=len(HUBS), desc="hub links"):
            linked.update(t for t in ls if TITLE_PAT.search(t) and not t.startswith(("Category:", "Template:")))
    titles = core + sorted(linked - set(core))

    done = set()
    if OUT_PATH.exists():
        with open(OUT_PATH) as f:
            done = {json.loads(line)["title"] for line in f}
    todo = [t for t in titles if t not in done]
    print(f"{len(core)} core + {len(titles) - len(core)} linked titles; "
          f"{len(done)} already saved, {len(todo)} to fetch", flush=True)

    kept, failed, missing, core_ok = 0, [], [], set()
    with open(OUT_PATH, "a") as out:
        for rnd, batch in enumerate([todo, None]):
            if batch is None:  # second round: retry what failed, after a pause
                if not failed:
                    break
                print(f"retrying {len(failed)} failed titles after 60 s", flush=True)
                time.sleep(60)
                batch, failed = failed, []
            for title in tqdm(batch, desc=f"articles (round {rnd + 1})", mininterval=10):
                status, d = fetch(title)
                if status == "failed":
                    failed.append(title)
                    continue
                if status == "missing":
                    missing.append(title)
                    continue
                if title in core:
                    core_ok.add(title)
                if d["title"] in done:  # e.g. a redirect to an article we already have
                    continue
                d["text"] = strip_tail(d["text"])
                if title not in core and not KEEP_PAT.search(d["text"]):
                    continue
                done.add(d["title"])
                out.write(json.dumps(d, ensure_ascii=False) + "\n")
                out.flush()
                kept += 1
    core_ok |= {t for t in core if t in done}
    print(f"saved {kept} new articles ({len(done)} total) -> {OUT_PATH}", flush=True)
    print(f"core articles available: {len(core_ok)}/{len(core)}", flush=True)
    print(f"still failed ({len(failed)}): {failed}", flush=True)
    print(f"no such article ({len(missing)}): {[t for t in missing if t in core]} (core only)", flush=True)


if __name__ == "__main__":
    main()
