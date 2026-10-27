"""Turn structured public data into natural-language documents.

* Carnegie Museum of Art open collection data, 2024 snapshot (one short document per artwork)
* NHL / MLB / ESPN public JSON APIs for Penguins, Pirates and Steelers schedules + rosters

Writing one fact-dense sentence per record makes these easy to retrieve with both
BM25 (exact names, numbers) and dense embeddings.

Usage:  python -m src.data.structured
"""
import json
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from .common import RAW_DIR, USER_AGENT, make_doc, write_docs

ET = ZoneInfo("America/New_York")
HEADERS = {"User-Agent": USER_AGENT}


def get(url):
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.json()


def eastern(utc_str):
    dt = datetime.fromisoformat(utc_str.replace("Z", "+00:00")).astimezone(ET)
    return dt.strftime("%A, %B %-d, %Y"), dt.strftime("%-I:%M %p ET"), dt


# ---------------------------------------------------------------- CMOA collection
def cmoa_docs():
    """Carnegie Museum of Art open data, 2024 snapshot of github.com/cmoa/collection (repo since removed;
    archived copy from web.archive.org, 2024-09-27). The CSV has one row per (artwork, artist)."""
    import csv
    import sys
    csv.field_size_limit(sys.maxsize)
    things = {}
    with open(RAW_DIR / "cmoa" / "cmoa_2024.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            t = things.setdefault(row["id"], {**row, "creators": []})
            name = row.get("full_name") or row.get("cited_name")
            if name:
                bits = [x for x in [row.get("nationality"), (row.get("birth_date") or "")[:4]] if x]
                c = name + (f" ({', '.join(bits)})" if bits else "")
                if c not in t["creators"]:
                    t["creators"].append(c)
    docs = []
    for o in things.values():
        title = (o.get("title") or "Untitled").strip()
        creator = "; ".join(o["creators"]) or "unknown artist"
        lines = [f"Carnegie Museum of Art collection: “{title}” by {creator}."]
        fields = [("Date created", o.get("creation_date")), ("Medium", o.get("medium")),
                  ("Classification", o.get("classification")),
                  ("Accession number", o.get("accession_number")), ("Credit line", o.get("credit_line")),
                  ("Department", o.get("department")), ("Date acquired", o.get("date_acquired")),
                  ("Currently displayed / location", o.get("physical_location"))]
        lines += [f"{k}: {v}." for k, v in fields if v]
        lines.append(f"The artist credited for “{title}” is {creator}. "
                     f"Carnegie Museum of Art lists “{title}” with accession number {o.get('accession_number')} "
                     f"and credit line “{o.get('credit_line')}”.")
        if o.get("provenance_text"):
            lines.append("Provenance: " + o["provenance_text"])
        url = o.get("web_url") or f"cmoa://{o['id']}"
        docs.append(make_doc("cmoa", url + "#" + o["id"], f"CMOA: {title}", "\n".join(lines)))
    return docs


# ---------------------------------------------------------------- Penguins (NHL)
def penguins_docs():
    docs = []
    games = get("https://api-web.nhle.com/v1/club-schedule-season/PIT/20262027")["games"]
    by_month = defaultdict(list)
    for g in games:
        day, time, dt = eastern(g["startTimeUTC"])
        home, away = g["homeTeam"], g["awayTeam"]
        name = lambda t: f"{t['placeName']['default']} {t['commonName']['default']}"
        kind = {1: "preseason", 2: "regular-season", 3: "playoff"}.get(g["gameType"], "")
        pit_home = home["abbrev"] == "PIT"
        opp = away if pit_home else home
        s = (f"On {day} at {time}, the Pittsburgh Penguins play a {kind} game "
             f"{'at home against' if pit_home else 'on the road against'} the {name(opp)} "
             f"({name(away)} at {name(home)}) at {g['venue']['default']} in {home['placeName']['default']}.")
        if "score" in home:
            s += f" Final score: {name(away)} {away['score']}, {name(home)} {home['score']}."
        by_month[dt.strftime("%B %Y")].append(s)
    for month, lines in by_month.items():
        docs.append(make_doc("nhl", f"https://www.nhl.com/penguins/schedule#{month}",
                             f"Pittsburgh Penguins schedule {month}",
                             f"Pittsburgh Penguins 2026-27 schedule, {month}:\n" + "\n".join(lines)))
    roster = get("https://api-web.nhle.com/v1/roster/PIT/20262027")
    lines = []
    for group, players in roster.items():
        for p in players:
            nm = f"{p['firstName']['default']} {p['lastName']['default']}"
            lines.append(f"{nm} is a Pittsburgh Penguins {group[:-1] if group.endswith('s') else group} "
                         f"(position {p.get('positionCode')}), jersey number {p.get('sweaterNumber')}, born "
                         f"{p.get('birthDate')} in {p.get('birthCity', {}).get('default', '')}, "
                         f"{p.get('birthCountry', '')}. Height {p.get('heightInInches')} in, weight "
                         f"{p.get('weightInPounds')} lb, shoots/catches {p.get('shootsCatches')}.")
    docs.append(make_doc("nhl", "https://www.nhl.com/penguins/roster", "Pittsburgh Penguins roster 2026-27",
                         "\n".join(lines)))
    return docs


# ---------------------------------------------------------------- Pirates (MLB)
def pirates_docs():
    docs = []
    roster = get("https://statsapi.mlb.com/api/v1/teams/134/roster?rosterType=40Man&hydrate=person")["roster"]
    lines = []
    for r in roster:
        p = r["person"]
        lines.append(f"{p['fullName']} is a Pittsburgh Pirates player ({r['position']['name']}), jersey number "
                     f"{r.get('jerseyNumber', p.get('primaryNumber', ''))}, born {p.get('birthDate')} in "
                     f"{p.get('birthCity', '')}, {p.get('birthStateProvince', p.get('birthCountry', ''))}. "
                     f"Bats {p.get('batSide', {}).get('description', '')}, throws "
                     f"{p.get('pitchHand', {}).get('description', '')}. Height {p.get('height')}, weight "
                     f"{p.get('weight')}. MLB debut {p.get('mlbDebutDate', 'n/a')}.")
    docs.append(make_doc("mlb", "https://www.mlb.com/pirates/roster/40-man", "Pittsburgh Pirates 40-man roster",
                         "\n".join(lines)))
    coaches = get("https://statsapi.mlb.com/api/v1/teams/134/coaches")["roster"]
    lines = [f"{c['person']['fullName']} is the {c['title']} for the Pittsburgh Pirates"
             f" (jersey number {c.get('jerseyNumber', 'n/a')})." for c in coaches]
    docs.append(make_doc("mlb", "https://www.mlb.com/pirates/roster/coaches", "Pittsburgh Pirates coaching staff",
                         "Pittsburgh Pirates coaches and staff:\n" + "\n".join(lines)))
    sched = get("https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=134&season=2027&hydrate=venue")
    by_month = defaultdict(list)
    for d in sched["dates"]:
        for g in d["games"]:
            day, time, dt = eastern(g["gameDate"])
            if g.get("status", {}).get("startTimeTBD") or time.startswith("3:33"):
                time = "a time to be determined"
            home, away = g["teams"]["home"]["team"]["name"], g["teams"]["away"]["team"]["name"]
            kind = {"S": "spring training", "R": "regular-season", "E": "exhibition"}.get(g["gameType"], "")
            by_month[dt.strftime("%B %Y")].append(
                f"On {day} at {time}, {away} at {home} ({kind} game) at {g['venue']['name']}.")
    for month, lines in by_month.items():
        docs.append(make_doc("mlb", f"https://www.mlb.com/pirates/schedule#{month}",
                             f"Pittsburgh Pirates schedule {month}",
                             f"Pittsburgh Pirates 2027 schedule, {month}:\n" + "\n".join(lines)))
    return docs


# ---------------------------------------------------------------- Steelers (ESPN API)
def steelers_docs():
    docs = []
    lines = []
    for season_type in (2, 3):
        data = get("https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/pit/schedule"
                   f"?season=2026&seasontype={season_type}")
        for ev in data.get("events", []):
            day, time, _ = eastern(ev["date"])
            comp = ev["competitions"][0]
            teams = {c["homeAway"]: c for c in comp["competitors"]}
            home, away = teams["home"]["team"]["displayName"], teams["away"]["team"]["displayName"]
            venue = comp.get("venue", {})
            s = (f"{ev.get('week', {}).get('text', '')}: on {day} at {time}, the {away} play at the {home} at "
                 f"{venue.get('fullName', '')} in {venue.get('address', {}).get('city', '')}.")
            if comp.get("status", {}).get("type", {}).get("completed"):
                score = lambda c: c.get("score", {}).get("displayValue", "")
                s += f" Final: {away} {score(teams['away'])}, {home} {score(teams['home'])}."
            lines.append(s)
    docs.append(make_doc("espn", "https://www.steelers.com/schedule/", "Pittsburgh Steelers 2026 schedule",
                         "Pittsburgh Steelers 2026 season schedule:\n" + "\n".join(lines)))
    roster = get("https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/pit/roster")
    lines = []
    for group in roster["athletes"]:
        for a in group["items"]:
            lines.append(f"{a['fullName']} is a Pittsburgh Steelers {a.get('position', {}).get('displayName', '')} "
                         f"({a.get('position', {}).get('abbreviation', '')}), jersey number {a.get('jersey', 'n/a')}, "
                         f"college: {a.get('college', {}).get('name', 'n/a')}, age {a.get('age', '')}, "
                         f"experience {a.get('experience', {}).get('years', 0)} years, height "
                         f"{a.get('displayHeight', '')}, weight {a.get('displayWeight', '')}.")
    if roster.get("coach"):
        c = roster["coach"][0]
        lines.append(f"The head coach of the Pittsburgh Steelers is {c['firstName']} {c['lastName']}.")
    docs.append(make_doc("espn", "https://www.steelers.com/team/players-roster/", "Pittsburgh Steelers roster 2026",
                         "\n".join(lines)))
    return docs


# ---------------------------------------------------------------- Allegheny County millage
def millage_docs():
    import re
    from bs4 import BeautifulSoup
    url = "https://apps.alleghenycounty.us/website/millmuni.asp"
    soup = BeautifulSoup(requests.get(url, headers=HEADERS, timeout=30).text, "lxml")
    lines = []
    for tr in soup.find_all("tr"):
        cells = [td.get_text(" ", strip=True) for td in tr.find_all("td", recursive=False)]
        if len(cells) != 5 or not re.fullmatch(r"[\d.]+", cells[3]):
            continue
        muni = re.sub(r"\s+\d$", "", cells[0])  # strip footnote markers like "Bethel Park 3"
        s = (f"{muni}'s 2026 real estate tax rate (municipal millage) is {float(cells[3]):g} mills ({cells[3]} mills). "
             f"Tax collector for {muni}: {cells[1] or 'n/a'}, phone {cells[2]}.")
        if cells[4] and cells[4] != "N/A":
            s += f" Land millage: {cells[4]} mills."
        lines.append(s)
    lines = list(dict.fromkeys(lines))
    return [make_doc("allegheny", url, "Allegheny County municipality tax millage rates 2026",
                     "Allegheny County Treasurer - Municipality Tax Millage Rates 2026:\n" + "\n".join(lines))]


# ---------------------------------------------------------------- PPG Paints Arena (saved page)
def ppg_docs():
    """Event cards from the PPG Paints Arena events page, saved by hand (the site refuses scripts)."""
    from bs4 import BeautifulSoup
    path = RAW_DIR / "manual" / "Events _ PPG Paints Arena.html"
    soup = BeautifulSoup(path.read_text(errors="ignore"), "lxml")
    lines = []
    for card in soup.select(".eventItem"):
        get = lambda sel: (card.select_one(sel).get_text(" ", strip=True) if card.select_one(sel) else "")
        month, day, weekday = get(".m-date__month"), get(".m-date__day"), get(".m-date__weekday").strip("| ")
        title = get(".title")
        time = card.get_text(" | ", strip=True).split("Event Starts | ")[-1].split(" |")[0]
        if not title:
            continue
        # page saved in Oct 2026 and lists upcoming events: Oct-Dec -> 2026, Jan-Sep -> 2027
        year = 2026 if month[:3] in ("Oct", "Nov", "Dec") else 2027
        lines.append(f"{title} at PPG Paints Arena on {weekday}, {month} {day}, {year}; event starts at {time}.")
    lines = list(dict.fromkeys(lines))
    return [make_doc("ppg", "https://www.ppgpaintsarena.com/events", "PPG Paints Arena upcoming events",
                     "Upcoming events at PPG Paints Arena, Pittsburgh:\n" + "\n".join(lines))]


# ---------------------------------------------------------------- CMU events calendar (iCal feed)
def cmu_ical_docs():
    """CMU's events calendar (LiveWhale) renders with JavaScript, but publishes an iCal feed."""
    import re
    url = "https://events.cmu.edu/live/ical/events"
    raw = requests.get(url, headers=HEADERS, timeout=60).text
    raw = re.sub(r"\r?\n[ \t]", "", raw)  # unfold continuation lines
    docs = []
    for block in raw.split("BEGIN:VEVENT")[1:]:
        fields = {}
        for line in block.split("END:VEVENT")[0].splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                fields.setdefault(key.split(";")[0], val.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";"))
        if "SUMMARY" not in fields or "DTSTART" not in fields:
            continue
        start = fields["DTSTART"]
        if "T" in start:
            dt = datetime.strptime(start[:15], "%Y%m%dT%H%M%S")
            if start.endswith("Z"):
                dt = dt.replace(tzinfo=ZoneInfo("UTC")).astimezone(ET)
            when = dt.strftime("%A, %B %-d, %Y at %-I:%M %p")
        else:
            when = datetime.strptime(start[:8], "%Y%m%d").strftime("%A, %B %-d, %Y (all day)")
        text = f"CMU event: {fields['SUMMARY']}. When: {when}."
        if fields.get("LOCATION"):
            text += f" Where: {fields['LOCATION']}."
        if fields.get("DESCRIPTION"):
            text += "\n" + re.sub(r"<[^>]+>", " ", fields["DESCRIPTION"])[:1500]
        docs.append(make_doc("cmu_ical", fields.get("URL") or f"{url}#{fields.get('UID', len(docs))}",
                             f"CMU event: {fields['SUMMARY']}", text))
    return docs


# ---------------------------------------------------------------- Downtown Pittsburgh events (JSON feed)
def downtown_docs():
    """downtownpittsburgh.com/events renders with JavaScript from a JSON feed; read the feed.
    Each occurrence of a recurring event is a separate entry, so group them per event."""
    import re
    base = "https://downtownpittsburgh.com/wp-json/vibemap/v1/events-data"
    events, page = defaultdict(lambda: {"dates": []}), 1
    while True:
        d = get(f"{base}?page={page}&per_page=100&start_date=2026-10-22T00:00:00")
        for e in d["events"]:
            m = e["meta"]
            key = (m.get("vibemap_event_name") or e["title"], m.get("vibemap_event_venue_name", ""))
            ev = events[key]
            ev.update(name=key[0], venue=key[1], address=m.get("vibemap_event_venue_address", ""),
                      organizer=m.get("vibemap_event_organizer", ""), url=m.get("vibemap_event_url") or e["permalink"],
                      desc=re.sub(r"<[^>]+>", " ", m.get("vibemap_event_description") or e.get("content") or ""))
            occ = re.search(r"_(\d{4})-(\d{2})-(\d{2})-(\d{2})-(\d{2})$", e["slug"])
            if occ:
                dt = datetime(*map(int, occ.groups()))
                ev["dates"].append(dt.strftime("%A, %B %-d, %Y at %-I:%M %p"))
        if not d["pagination"]["has_more"]:
            break
        page += 1
    docs = []
    for ev in events.values():
        dates = list(dict.fromkeys(ev["dates"]))
        text = (f"Downtown Pittsburgh event: {ev['name']}, at {ev['venue']} ({ev['address']})."
                + (f" Presented by {ev['organizer']}." if ev["organizer"] else "")
                + (f"\nDates: {'; '.join(dates[:40])}" + (f" (and {len(dates) - 40} more)" if len(dates) > 40 else "") + "."
                   if dates else "")
                + "\n" + re.sub(r"\s+", " ", ev["desc"]).strip()[:1500])
        docs.append(make_doc("downtown_feed", ev["url"], f"{ev['name']} ({ev['venue']})", text))
    return docs


# ---------------------------------------------------------------- CMU academic calendar (grid PDF)
CAL_PDF = RAW_DIR / "manual" / "2627-academic-calendar.pdf"
CAL_COL0, CAL_COL_W = 111.5, 82.6  # x of the Sunday day-number, and column width (points)
CAL_SKIP_LINE = r"OFFICIAL|Total=|^month\b|^week\b|Proposed:|Approved:|Updated:"


def _cal_rows(page):
    """Group a page's words into lines; return (number_rows, other_lines).
    A number row is a line holding a day number (1-31) at each of the 7 column positions."""
    import re
    lines = defaultdict(list)
    for w in page.extract_words():
        lines[round(w["top"])].append(w)
    num_rows, other = [], []
    for top in sorted(lines):
        ws = sorted(lines[top], key=lambda w: w["x0"])
        days = {}
        for w in ws:
            col = (w["x0"] - CAL_COL0) / CAL_COL_W
            if w["text"].isdigit() and 1 <= int(w["text"]) <= 31 and abs(col - round(col)) < 0.08 and 0 <= round(col) <= 6:
                days[round(col)] = int(w["text"])
        if len(days) == 7:
            num_rows.append((top, [days[i] for i in range(7)]))
        elif not re.search(CAL_SKIP_LINE, " ".join(w["text"] for w in ws)):
            other.append((top, ws))
    return num_rows, other


def cmu_calendar_docs():
    """Tie each event in the CMU academic calendar grid to its real date."""
    from datetime import date, timedelta
    import pdfplumber
    day_events = defaultdict(list)
    notes, sunday = [], None
    with pdfplumber.open(CAL_PDF) as pdf:
        for page in pdf.pages:
            num_rows, other = _cal_rows(page)
            if not num_rows:  # pages without a grid (footnotes, version history)
                notes.append(page.extract_text() or "")
                continue
            # a "Calendar Notes" block under the last week belongs to the notes, not to that week's cells
            notes_top = min([t for t, ws in other if " ".join(w["text"] for w in ws).startswith("Calendar Notes")],
                            default=page.height - 60)
            notes.append(" ".join(" ".join(w["text"] for w in ws) for t, ws in other if t >= notes_top))
            for i, (top, days) in enumerate(num_rows):
                # work out this row's Sunday: one week after the last row, else search forward for a match
                cand = sunday + timedelta(days=7) if sunday else date(2026, 8, 1)
                for _ in range(60):
                    if cand.weekday() == 6 and cand.day == days[0] and (cand + timedelta(days=6)).day == days[6]:
                        break
                    cand += timedelta(days=1 if sunday is None else 7)
                else:
                    raise ValueError(f"could not place calendar row {days}")
                sunday = cand
                bottom = num_rows[i + 1][0] if i + 1 < len(num_rows) else notes_top
                cells = defaultdict(list)
                for line_top, ws in other:
                    if top < line_top < bottom:
                        for w in ws:
                            col = int((w["x0"] + 2 - (CAL_COL0 - 6)) // CAL_COL_W)
                            if 0 <= col <= 6:  # skips the month letters (left) and week numbers (right)
                                cells[col].append(w["text"])
                for col, words in cells.items():
                    day_events[sunday + timedelta(days=col)].append(" ".join(words))
    lines = [f"{d.strftime('%A, %B %-d, %Y')}: {'; '.join(evs)}" for d, evs in sorted(day_events.items())]
    text = ("Carnegie Mellon University 2026-2027 official academic calendar (Fall 2026, Spring 2027, Summer 2027). "
            "Events by date:\n" + "\n".join(f"CMU academic calendar - {l}." for l in lines)
            + "\n\nNotes:\n" + "\n".join(notes))
    return [make_doc("cmu_calendar", "cmu.edu academic calendar 2026-27 (PDF provided by user)",
                     "CMU 2026-27 academic calendar", text)]


# ---------------------------------------------------------------- City of Pittsburgh open data (WPRDC)
WPRDC = "https://data.wprdc.org/dataset/"


def wprdc_docs():
    """Neighborhoods, parks and city-designated historic sites: one sentence per record.
    CSVs were downloaded from the WPRDC datastore into data/raw/wprdc/ on 2026-10-23."""
    import csv

    def rows(name):
        return list(csv.DictReader(open(RAW_DIR / "wprdc" / f"{name}.csv", encoding="utf-8")))

    hoods = sorted({(r["hood"].strip(), float(r["acres"]), float(r["sqmiles"])) for r in rows("neighborhoods")})
    hood_lines = [f"{h} is one of the City of Pittsburgh's official neighborhoods, covering about {a:.0f} acres "
                  f"({s:.2f} square miles)." for h, a, s in hoods]

    park_lines = []
    for r in rows("parks"):
        name = (r["updatepknm"] or r["origpkname"]).strip()
        s = f"{name} is a {r['final_cat'].strip().lower() or 'park'} in the City of Pittsburgh"
        if r["acreage"]:
            s += f", about {float(r['acreage']):.1f} acres"
        others = {x.strip() for x in (r["origpkname"], r["alterntnam"]) if x.strip() and x.strip() != name}
        if others:
            s += f" (also known as {' / '.join(sorted(others))})"
        park_lines.append(s + ".")

    site_lines = []
    for r in rows("historic_sites"):
        s = f"{r['name'].strip()} at {r['address'].strip()} is a City of Pittsburgh designated individual historic site"
        if r["alternativ"].strip():
            s += f" (also called {r['alternativ'].strip()})"
        site_lines.append(s + ".")

    return [
        make_doc("wprdc", WPRDC + "neighborhoods2", "City of Pittsburgh neighborhoods (official list)",
                 f"The City of Pittsburgh has {len(hoods)} official neighborhoods.\n" + "\n".join(hood_lines)),
        make_doc("wprdc", WPRDC + "parks1", "City of Pittsburgh parks", "\n".join(sorted(set(park_lines)))),
        make_doc("wprdc", WPRDC + "city-designated-individual-historic-sites",
                 "City of Pittsburgh designated individual historic sites", "\n".join(sorted(set(site_lines)))),
    ]


def main():
    for name, fn in [("wprdc", wprdc_docs),("cmu_calendar", cmu_calendar_docs), ("downtown_feed", downtown_docs),("ppg", ppg_docs),("cmu_ical", cmu_ical_docs), ("millage", millage_docs),("cmoa", cmoa_docs),("penguins_api", penguins_docs),
                     ("pirates_api", pirates_docs), ("steelers_api", steelers_docs)]:
        try:
            docs = fn()
            print(f"{name}: {len(docs)} docs ->", write_docs(docs, name))
        except Exception as e:
            print(f"{name}: FAILED {e!r}")


if __name__ == "__main__":
    main()
