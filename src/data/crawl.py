"""Polite breadth-first crawler for the seed websites.

For each seed we follow links that stay under its allowed URL prefixes, up to
max_depth / max_pages. HTML main content is extracted with trafilatura (falling
back to BeautifulSoup); linked PDFs are downloaded and parsed with pdfplumber.
Seeds run in parallel (one thread per site), requests within a site are serial.

Usage:  python -m src.data.crawl [seed_name ...]
"""
import io
import sys
import time
import urllib.robotparser
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urldefrag, urljoin, urlparse

import pdfplumber
import requests
import trafilatura
from bs4 import BeautifulSoup

from . import sidearm
from .common import USER_AGENT, make_doc, write_docs
from .seeds import SEEDS

SKIP_EXT = (".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".mp4", ".mp3", ".zip",
            ".ics", ".css", ".js", ".xml", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx")
SKIP_WORDS = ("login", "signin", "cart", "checkout", "/wp-json", "mailto:", "tel:", "javascript:",
              "/feed", "?share=", "/print/", "facebook.com", "twitter.com", "instagram.com")
MAX_PDF_BYTES = 30_000_000


def normalize(url: str) -> str:
    url, _ = urldefrag(url)
    return url.rstrip("/") if urlparse(url).path not in ("", "/") else url


def html_to_text(html: str, url: str):
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else url
    text = trafilatura.extract(html, url=url, include_tables=True, include_links=False,
                               favor_recall=True) or ""
    if len(text) < 200:  # trafilatura sometimes drops listing pages; fall back to all visible text
        for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "form"]):
            tag.decompose()
        text = soup.get_text("\n", strip=True)
    return title, text, soup


def pdf_to_text(data: bytes) -> str:
    pages = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
    return "\n\n".join(pages)


class SiteCrawler:
    def __init__(self, seed: dict):
        self.seed = seed
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.robots = {}
        self.delay = seed.get("delay", 0.5)

    def allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        if base not in self.robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                resp = self.session.get(base + "/robots.txt", timeout=10)
                rp.parse(resp.text.splitlines() if resp.status_code == 200 else [])
            except requests.RequestException:
                rp.parse([])
            self.robots[base] = rp
            crawl_delay = rp.crawl_delay(USER_AGENT)  # honor the site's requested wait between requests
            if crawl_delay:
                self.delay = max(self.delay, float(crawl_delay))
        return self.robots[base].can_fetch(USER_AGENT, url)

    def in_scope(self, url: str) -> bool:
        low = url.lower()
        if any(w in low for w in SKIP_WORDS) or low.endswith(SKIP_EXT):
            return False
        if any(x in low for x in self.seed.get("deny", [])):
            return False
        return any(url.startswith(p) for p in self.seed["allow"])

    def crawl(self):
        name, max_pages, max_depth = self.seed["name"], self.seed["max_pages"], self.seed["max_depth"]
        queue = deque((normalize(u), 0) for u in self.seed["start"])
        seen = {u for u, _ in queue}
        docs, fetched = [], 0
        while queue and fetched < max_pages:
            url, depth = queue.popleft()
            is_pdf = urlparse(url).path.lower().endswith(".pdf")
            if not self.allowed(url):
                continue
            try:
                resp = self.session.get(url, timeout=25, stream=is_pdf)
                fetched += 1
                time.sleep(self.delay)
                if resp.status_code != 200:
                    continue
                ctype = resp.headers.get("Content-Type", "")
                if is_pdf or "application/pdf" in ctype:
                    if int(resp.headers.get("Content-Length") or 0) > MAX_PDF_BYTES:
                        continue
                    text = pdf_to_text(resp.content)
                    title = urlparse(url).path.rsplit("/", 1)[-1]
                    if len(text) > 100:
                        docs.append(make_doc(name, url, title, text))
                    continue
                if "html" not in ctype:
                    continue
                title, text, soup = html_to_text(resp.text, url)
                schedule = sidearm.schedule_text(soup, title, url)  # college athletics schedule pages
                if schedule:
                    text = schedule + "\n\n" + text
            except Exception as e:  # network / parse errors: skip the page
                print(f"[{name}] error {url}: {e}", file=sys.stderr)
                continue
            if len(text) > 100:
                docs.append(make_doc(name, url, title, text))
            if depth >= max_depth:
                continue
            for a in soup.find_all("a", href=True):
                link = normalize(urljoin(url, a["href"]))
                if link in seen:
                    continue
                is_link_pdf = link.lower().endswith(".pdf")
                # PDFs linked from an in-scope page are kept even when hosted elsewhere
                if self.in_scope(link) or (is_link_pdf and self.seed.get("pdfs", True)):
                    seen.add(link)
                    queue.append((link, depth + 1))
            if fetched % 50 == 0:
                print(f"[{name}] fetched {fetched}, docs {len(docs)}, queue {len(queue)}", flush=True)
        path = write_docs(docs, f"crawl_{name}")
        print(f"[{name}] done: fetched {fetched}, kept {len(docs)} docs -> {path}", flush=True)
        return name, len(docs)


def main(names):
    seeds = [s for s in SEEDS if not names or s["name"] in names]
    with ThreadPoolExecutor(max_workers=12) as pool:
        for name, n in pool.map(lambda s: SiteCrawler(s).crawl(), seeds):
            pass


if __name__ == "__main__":
    main(sys.argv[1:])
