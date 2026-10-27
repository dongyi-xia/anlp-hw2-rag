"""Crawl seeds: the handout's recommended sites plus sources the dev questions point to
(venues, college athletics, museums). Each seed lists start URLs, URL prefixes the crawler
may follow, and a page budget."""

MONTHS = ["october", "november", "december", "january", "february", "march",
          "april", "may", "june", "july", "august", "september"]


def site(name, start, allow=None, max_pages=200, max_depth=2, **kw):
    if isinstance(start, str):
        start = [start]
    return dict(name=name, start=start, allow=allow or start, max_pages=max_pages,
                max_depth=max_depth, **kw)


def athletics(name, domain, sports):
    """Sidearm-style college athletics sites: schedules + rosters for each sport."""
    start = []
    for s in sports:
        start += [f"https://{domain}/sports/{s}/schedule", f"https://{domain}/sports/{s}/schedule/2026-27",
                  f"https://{domain}/sports/{s}/schedule/2026", f"https://{domain}/sports/{s}/roster"]
    return site(name, start, allow=[f"https://{domain}/sports/"], max_pages=len(start) + 40,
                max_depth=0, pdfs=False)


COLLEGE_SPORTS = ["football", "mens-basketball", "womens-basketball", "womens-volleyball",
                  "mens-soccer", "womens-soccer", "wrestling", "mens-ice-hockey", "womens-ice-hockey",
                  "baseball", "softball", "womens-lacrosse", "mens-lacrosse"]

SEEDS = [
    # --- General info / history ---
    site("cmu", ["https://www.cmu.edu/about/", "https://www.cmu.edu/about/history.html",
                 "https://www.cmu.edu/about/facts.html", "https://www.cmu.edu/about/awards.html",
                 "https://www.cmu.edu/about/traditions.html", "https://www.cmu.edu/leadership/"],
         allow=["https://www.cmu.edu/about", "https://www.cmu.edu/leadership",
                "https://www.cmu.edu/engage/alumni/events", "https://www.cmu.edu/student-affairs/traditions"],
         max_pages=250),
    site("cmu_events", ["https://events.cmu.edu/", "https://www.cmu.edu/engage/alumni/events/campus/index.html"],
         allow=["https://events.cmu.edu/", "https://www.cmu.edu/engage/alumni/events"], max_pages=300),
    site("pittsburghpa", ["https://www.pittsburghpa.gov/Home", "https://www.pittsburghpa.gov/finance/tax-forms",
                          "https://pittsburghpa.gov/finance/tax-forms"],
         allow=["https://www.pittsburghpa.gov/", "https://pittsburghpa.gov/"], max_pages=250),
    site("visitpittsburgh", ["https://www.visitpittsburgh.com/",
                             "https://www.visitpittsburgh.com/events-festivals/",
                             "https://www.visitpittsburgh.com/events-festivals/food-festivals/",
                             "https://www.visitpittsburgh.com/things-to-do/pittsburgh-sports-teams/",
                             "https://www.visitpittsburgh.com/restaurants-culinary/",
                             "https://www.visitpittsburgh.com/things-to-do/"],
         allow=["https://www.visitpittsburgh.com/events-festivals", "https://www.visitpittsburgh.com/things-to-do",
                "https://www.visitpittsburgh.com/restaurants-culinary", "https://www.visitpittsburgh.com/about-pittsburgh",
                "https://www.visitpittsburgh.com/blog", "https://www.visitpittsburgh.com/neighborhoods",
                "https://www.visitpittsburgh.com/directory"],
         max_pages=700, max_depth=3, deny=["?page=", "/plan-your-trip/"]),

    # --- Events ---
    site("pittsburgh_events", [f"https://pittsburgh.events/{m}/" for m in MONTHS],
         allow=["https://pittsburgh.events/"], max_pages=2500, max_depth=2, delay=0.3),
    site("visitpittsburgh_events", ["https://www.visitpittsburgh.com/events-festivals/annual-events/",
                                    "https://www.visitpittsburgh.com/events-festivals/holidays/"],
         allow=["https://www.visitpittsburgh.com/events-festivals"], max_pages=300, max_depth=1),
    site("theaters", ["https://www.ppt.org/", "https://www.pbt.org/", "https://www.pittsburghclo.org/",
                      "https://citytheatrecompany.org/"],
         allow=["https://www.ppt.org/", "https://www.pbt.org/", "https://www.pittsburghclo.org/",
                "https://citytheatrecompany.org/"], max_pages=300),
    site("venues2", ["https://www.acrisurestadium.com/events", "https://www.promowestlive.com/pittsburgh/stage-ae"],
         allow=["https://www.acrisurestadium.com/", "https://www.promowestlive.com/pittsburgh"], max_pages=150),
    site("downtown", ["https://downtownpittsburgh.com/events/", "https://downtownpittsburgh.com/play/"],
         allow=["https://downtownpittsburgh.com/events", "https://downtownpittsburgh.com/event"], max_pages=250),
    site("venues", ["https://www.thunderbirdmusichall.com/", "https://www.mrsmalls.com/",
                    "https://www.arcadecomedytheater.com/", "https://improv.com/pittsburgh/",
                    "https://www.librarymusichall.org/", "https://www.ppgpaintsarena.com/events",
                    "https://www.stagepgh.com/", "https://www.cityofbridgestheater.com/"],
         allow=["https://www.thunderbirdmusichall.com/", "https://www.mrsmalls.com/",
                "https://www.arcadecomedytheater.com/", "https://improv.com/pittsburgh",
                "https://www.librarymusichall.org/", "https://www.ppgpaintsarena.com/"],
         max_pages=350),

    # --- Music & culture ---
    site("symphony", "https://www.pittsburghsymphony.org/", max_pages=300),
    site("opera", "https://pittsburghopera.org/", max_pages=250),
    site("trustarts", ["https://trustarts.org/", "https://trustarts.org/calendar",
                       "https://trustarts.org/pct_home/about"], allow=["https://trustarts.org/"], max_pages=400),
    site("carnegiemuseums", ["https://carnegiemuseums.org/", "https://carnegieart.org/",
                             "https://carnegiemnh.org/", "https://carnegiesciencecenter.org/",
                             "https://www.warhol.org/"],
         max_pages=500),
    site("heinz", ["https://www.heinzhistorycenter.org/", "https://www.heinzhistorycenter.org/visit/"],
         allow=["https://www.heinzhistorycenter.org/"], max_pages=250, delay=10.0),  # robots.txt asks for Crawl-delay: 10
    site("cmu_news", "https://www.cmu.edu/news/", max_pages=150, max_depth=2),
    site("frick", "https://www.thefrickpittsburgh.org/", max_pages=200),
    site("museums_misc", ["https://www.mattress.org/", "https://www.phipps.conservatory.org/",
                          "https://www.pittsburghzoo.org/", "https://clementemuseum.com/",
                          "https://www.photoantiquities.org/", "https://thewestmoreland.org/",
                          "https://www.huntbotanical.org/", "https://www.duquesneincline.org/",
                          "https://childrensmuseumpgh.org/", "https://www.awaacc.org/"],
         max_pages=400, max_depth=1),

    # --- Food ---
    site("food", ["https://www.picklesburgh.com/", "https://www.pghtacofest.com/",
                  "https://pittsburghrestaurantweek.com/", "https://littleitalydays.com/",
                  "https://bananasplitfest.com/"], max_pages=200),

    # --- Sports (pro) ---
    site("steelers", ["https://www.steelers.com/team/players-roster/", "https://www.steelers.com/schedule/",
                      "https://www.steelers.com/history/", "https://www.steelers.com/team/coaches-roster/",
                      "https://www.steelers.com/team/front-office-roster/"],
         allow=["https://www.steelers.com/team/", "https://www.steelers.com/schedule",
                "https://www.steelers.com/history"], max_pages=150, max_depth=1),
    site("pirates", ["https://www.mlb.com/pirates/roster/coaches", "https://www.mlb.com/pirates/roster",
                     "https://www.mlb.com/pirates/history", "https://www.mlb.com/pirates/ballpark",
                     "https://www.mlb.com/pirates/team/front-office"],
         allow=["https://www.mlb.com/pirates/history", "https://www.mlb.com/pirates/ballpark",
                "https://www.mlb.com/pirates/roster", "https://www.mlb.com/pirates/team"],
         max_pages=120, max_depth=1),
    site("penguins", ["https://www.nhl.com/penguins/schedule", "https://www.nhl.com/penguins/team/history",
                      "https://www.nhl.com/penguins/tickets/promotions", "https://www.nhl.com/penguins/roster"],
         allow=["https://www.nhl.com/penguins/team", "https://www.nhl.com/penguins/tickets/promotions",
                "https://www.nhl.com/penguins/schedule"], max_pages=120, max_depth=1),

    # --- Sports (college) ---
    athletics("pitt", "pittsburghpanthers.com", COLLEGE_SPORTS),
    athletics("chatham", "gochathamcougars.com", COLLEGE_SPORTS),  # chathamathletics.com is no longer Chatham's site
    athletics("rmu", "rmucolonials.com", COLLEGE_SPORTS),
    athletics("duquesne", "goduquesne.com", COLLEGE_SPORTS),
    # CMU athletics uses PrestoSports URLs: /sports/<code>/2026-27/schedule
    site("cmu_athletics", [f"https://athletics.cmu.edu/sports/{c}/{y}/{p}"
                           for c in ["mbkb", "wbkb", "fball", "wvball", "msoc", "wsoc", "wrest", "mswimdive",
                                     "wswimdive", "mxc", "wxc", "mten", "wten", "mtrack", "wtrack", "mgolf"]
                           for y, p in [("2026-27", "schedule"), ("2026", "schedule"), ("2026-27", "roster")]],
         allow=["https://athletics.cmu.edu/sports/"], max_pages=60, max_depth=0, pdfs=False),
    athletics("pointpark", "pointparkathletics.com", COLLEGE_SPORTS),
]

# --- Added 2026-10-23 from an outside source list ---
# Robots.txt crawl delays are honored automatically (Brookline asks 20 s, Aviary/Silver Eye/PVGP 10 s).
SEEDS += [
    # CMU traditions and history
    site("cmu_buggy", ["https://cmubuggy.org/history/", "https://cmubuggy.org/reference/",
                       "https://cmubuggy.org/news/2019/09/100-years-of-buggy-history-intro-and-1920/"],
         allow=["https://cmubuggy.org/history", "https://cmubuggy.org/reference", "https://cmubuggy.org/news/"],
         max_pages=400, max_depth=2, deny=["/news/category/", "/news/page/"]),
    site("cmu_oral_history", "https://library.cmu.edu/university-archives/initiatives/oral-history",
         max_pages=10, max_depth=0),
    # Pittsburgh history and neighborhoods
    site("phlf", "https://phlf.org/",
         allow=["https://phlf.org/about", "https://phlf.org/preservation", "https://phlf.org/education-department",
                "https://phlf.org/news", "https://phlf.org/events"], max_pages=250, max_depth=3),
    site("riversofsteel", "https://riversofsteel.com/", max_pages=200,
         deny=["/shop", "/donate", "/membership"]),
    site("brookline", "https://www.brooklineconnection.com/",
         allow=["https://www.brooklineconnection.com/history/"], max_pages=180, max_depth=2, pdfs=False),
    site("squirrelhill_history", "https://squirrelhillhistory.org/", max_pages=150, deny=["/shop", "/product"]),
    site("lawrenceville_history", "https://www.lawrencevillehistoricalsociety.org/", max_pages=150),
    site("stripdistrict", "https://www.stripdistrictneighbors.org/", max_pages=100),
    site("augustwilsonhouse", "https://augustwilsonhouse.org/", max_pages=20, max_depth=1),
    # Public art guides (PDFs)
    site("public_art", ["https://shiftworkspgh.org/resources/publications/",
                        "https://shiftworkspgh.org/wp-content/uploads/2020/08/OPA_ArtinPublicPlaces_Full_2016.pdf",
                        "https://engage.pittsburghpa.gov/public-art-collection"],
         allow=["https://shiftworkspgh.org/resources/publications/"], max_pages=40, max_depth=1),
    # Museums and cultural institutions
    site("aviary", "https://www.aviary.org/", max_pages=150, deny=["/shop", "/animals/"]),
    site("contemporarycraft", "https://contemporarycraft.org/", max_pages=150, deny=["/shop", "/product"]),
    site("silvereye", "https://silvereye.org/", max_pages=120),
    site("glasscenter", "https://www.pittsburghglasscenter.org/", max_pages=150, deny=["/shop", "/product"]),
    site("soldiers_sailors", "https://www.soldiersandsailorshall.org/", max_pages=100),
    # Festivals and annual events
    site("pvgp", "https://pvgp.org/", max_pages=100),
    site("filmpittsburgh", "https://filmpittsburgh.org/", max_pages=200),
    site("anthrocon", "https://www.anthrocon.org/", max_pages=100),
    site("fringe", "https://pittsburghfringe.org/", max_pages=80),
    site("reelq", "https://www.reelq.org/", max_pages=80),
]
