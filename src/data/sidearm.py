"""Read game schedules from SIDEARM Sports athletics sites (Pitt, Robert Morris, Duquesne, Chatham).

General text extraction drops parts of these schedule tables (e.g. opponent names), so each game
is rewritten as one self-contained sentence. Two page layouts exist:
  * classic: <li class="sidearm-schedule-game"> rows (RMU, Duquesne, Chatham)
  * newer:   game cards with data-test-id="s-game-card-standard__root" (Pitt)
"""
import re

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SCHOOLS = {"pittsburghpanthers.com": "Pitt (University of Pittsburgh)", "rmucolonials.com": "Robert Morris University",
           "goduquesne.com": "Duquesne University", "gochathamcougars.com": "Chatham University"}
TIME_RE = re.compile(r"\d{1,2}(?::\d{2})?\s?[AP]\.?M\.?(?:\s\([A-Z]{2}\))?|TBA|TBD|Noon", re.I)
DAY_RE = re.compile(r"([A-Z][a-z]{2})\.? (\d{1,2})\s*\((\w+)\)\s*(.*)")


def _date(day_text, page_title):
    """'Nov 6 (Fri)' -> 'Fri Nov 6, 2026'; also returns any time text that follows the date."""
    m = DAY_RE.search(day_text)
    if not m:
        return day_text, ""
    mon, d, wd, rest = m.groups()
    year = _season_year(mon, page_title)
    return f"{wd} {mon} {d}" + (f", {year}" if year else ""), rest.strip()


def _text(node, selector):
    found = node.select_one(selector)
    return re.sub(r"\s+", " ", found.get_text(" ", strip=True)).strip() if found else ""


def _season_year(month_abbr, page_title):
    """Pages are titled like '2026 Football Schedule' or '2026-27 Men's Basketball Schedule'."""
    m = re.search(r"(20\d\d)(?:-(\d\d))?", page_title)
    if not m:
        return ""
    start = int(m.group(1))
    if m.group(2) and month_abbr[:3] in MONTHS[:7]:  # Jan-Jul of a two-year season
        return str(start + 1)
    return str(start)


def _label(page_title):
    """'2026 Football Schedule - Duquesne University Athletics' -> ('Duquesne University', '2026 Football')"""
    parts = [p.strip() for p in re.split(r"\s[-|]\s", page_title)]
    team = parts[0].replace(" Schedule", "")
    school = next((p.replace(" Athletics", "").replace("Official Athletics Website", "").strip()
                   for p in parts[1:] if "Athletics" in p), "")
    return school, team


def schedule_text(soup, page_title, url=""):
    """Return one line per game, or None if the page has no SIDEARM schedule."""
    school, team = _label(page_title)
    school = next((name for dom, name in SCHOOLS.items() if dom in url), school)
    team = re.sub(r"\s*#\w+", "", team)
    lines = []
    for g in soup.select(".sidearm-schedule-game"):
        opponent = _text(g, ".sidearm-schedule-game-opponent-name")
        if not opponent:
            continue
        vs = _text(g, ".sidearm-schedule-game-conference-vs") or ("at" if "sidearm-schedule-game-away" in g.get("class", []) else "vs")
        full = re.search(r"- ([A-Z][a-z]+ \d{1,2}, \d{4})", g.get_text(" ", strip=True))
        time = _text(g, ".sidearm-schedule-game-time")
        if full:
            date = full.group(1)
        else:
            date, extra = _date(_text(g, ".sidearm-schedule-game-opponent-date"), page_title)
            time = time or extra
        lines.append((date, time, vs, opponent, _text(g, ".sidearm-schedule-game-location"),
                      _text(g, ".sidearm-schedule-game-result")))
    for c in soup.select('[data-test-id="s-game-card-standard__root"]'):
        opponent = _text(c, '[data-test-id="s-game-card-standard__header-team-opponent-link"]')
        if not opponent:
            continue
        vs = c.get_text(" ", strip=True).split(" ")[0]
        vs = vs if vs in ("vs", "at", "vs.") else ""
        day = _text(c, '[data-test-id="s-game-card-standard__header-game-date"]')
        time = _text(c, '[data-test-id="s-game-card-standard__header-game-time"]')
        date, extra = _date(day or time, page_title)  # past games put the date in the time slot
        if not day:
            time = extra
        place = ", ".join(x for x in [
            _text(c, '[data-test-id="s-game-card-facility-and-location__standard-facility-title"]'),
            _text(c, '[data-test-id="s-game-card-facility-and-location__standard-location-details"]')] if x)
        lines.append((date, time, vs, opponent,
                      place, _text(c, '[data-test-id="s-game-card-standard__header-game-team-score"]')))
    if not lines:
        return None
    who = f"{school} {team}".strip()
    out = [f"{who} schedule (one line per game):"]
    for date, time, vs, opponent, place, result in lines:
        t = TIME_RE.search(time or "")
        time = t.group(0) if t else ""  # drop TV/radio text that shares the time field
        s = f"{who}: {date}" + (f" at {time}" if time else "") + f" - {school or 'team'} {vs} {opponent}".replace("  ", " ")
        if place:
            s += f", location: {place.rstrip('.')}"
        if result:
            s += f". Result: {result}"
        out.append(s + ".")
    return "\n".join(out)
