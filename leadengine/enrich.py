"""Step 3: find each company's website and download its most useful pages."""
import ipaddress
import re
import socket
import urllib.robotparser
from functools import lru_cache
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .browser import render
from .common import UA, cached, log

NOT_COMPANY_SITES = re.compile(r"arbeitsagentur|hogapage|stepstone|indeed|linkedin|xing|facebook|softgarden|personio|"
                               r"jobs?\.|jobware|stellenanzeigen|kununu|meinestelle|join\.com|jobbörse|joblift", re.I)
# What to look for in links, best first within each group
PAGE_GROUPS = {
    "impressum": r"impressum|imprint|legal.?notice",
    "careers": r"karriere|career|benefit|arbeiten.?bei|als.?arbeitgeber|jobs?\b|wir.?bieten",
    "about": r"ueber.?uns|über.?uns|about|unternehmen|company|zahlen|fakten|standort|location",
    "team": r"\bteam\b|ansprechpartner|management|geschäftsführung|geschaeftsfuehrung|vorstand",
    "news": r"news|presse|press|aktuell|blog|magazin",
}


@lru_cache(maxsize=2000)
def is_public(host):
    try:
        return all(ipaddress.ip_address(i[4][0]).is_global for i in socket.getaddrinfo(host, 443))
    except (OSError, ValueError):
        return False


@lru_cache(maxsize=1000)
def robots(base):
    rp = urllib.robotparser.RobotFileParser()
    try:
        r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=10)
        rp.parse(r.text.splitlines() if r.status_code == 200 else [])
    except requests.RequestException:
        rp.parse([])
    return rp


def absolute_links(base, soup):
    links = []
    for a in soup.find_all("a", href=True):
        try:
            url = urljoin(base, a["href"]).split("#")[0]
            urlparse(url).hostname
        except ValueError:  # broken template links such as http://[better_search]/
            continue
        links.append([url, a.get_text(" ", strip=True)[:80]])
    return links


ALMOST_EMPTY = 400   # characters of text; below this the page probably needs JavaScript


def parse(address, html):
    soup = BeautifulSoup(html[:3_000_000], "html.parser")
    links = absolute_links(address, soup)
    for tag in soup(["script", "style", "noscript", "svg", "nav", "form"]):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    return {"url": address, "title": title, "text": re.sub(r"\s+", " ", soup.get_text(" ")).strip(), "links": links[:600]}


def fetch(url):
    """Return {url, text, links} for one public web page, or None. Uses a real browser only if the simple way finds no text."""
    page = download(url)
    if not page or len(page["text"]) >= ALMOST_EMPTY:
        return page

    def make():
        got = render(page["url"], is_public)
        return parse(*got) if got else {}
    better = cached("rendered", page["url"], make, 14)
    return better if better and len(better["text"]) > len(page["text"]) else page


def download(url):
    def make():
        try:
            u = urlparse(url)
            u.hostname
        except ValueError:
            return {}
        if u.scheme not in ("http", "https") or not u.hostname or not is_public(u.hostname):
            return {}
        if not robots(f"{u.scheme}://{u.netloc}").can_fetch(UA, url):
            return {}
        try:
            r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "de,en;q=0.7"}, timeout=20)
        except requests.RequestException:
            return {}
        if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
            return {}
        if r.encoding and r.encoding.lower() == "iso-8859-1":
            r.encoding = r.apparent_encoding
        return parse(r.url, r.text)
    return cached("page", url, make, 14) or None


def clean_address(text):
    """'izt-labs.de (not confirmed)' -> 'https://izt-labs.de'"""
    m = re.search(r"(https?://)?((?:[\w-]+\.)+[a-z]{2,}(?:/[^\s)]*)?)", text or "", re.I)
    return (m[1] or "https://") + m[2] if m else ""


def site_root(url):
    url = url if "//" in url else "https://" + url
    u = urlparse(url)
    return f"{u.scheme}://{u.netloc}" if u.netloc else ""


def belongs_to(page, key):
    """The page must mention the company's distinctive words, so a guessed domain cannot be a stranger's."""
    words = [w for w in key.split() if len(w) > 2] or [key]
    hay = (page["title"] + " " + page["text"]).lower()
    return all(re.search(r"\b" + re.escape(w), hay) for w in words[:2])


def find_website(company):
    key = company["key"]
    hints = [site_root(h) for h in company["website_hints"] if not NOT_COMPANY_SITES.search(h)]
    ascii_key = key.translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    words = ascii_key.split()
    guesses = []
    for stem in dict.fromkeys(["".join(words), "-".join(words), "-".join(words[:2]), "".join(words[:2])] + ([words[0]] if len(words[0]) > 4 else [])):
        guesses += [f"https://www.{stem}.de", f"https://www.{stem}.com"]
    for root in dict.fromkeys([h for h in hints if h] + guesses):
        page = fetch(root)
        if page and len(page["text"]) > 80 and belongs_to(page, key):
            return page["url"]
    return ""


def read_site(website):
    """Homepage plus the best page or two from each group."""
    home = fetch(website)
    if not home:
        return []
    domain = ".".join(urlparse(home["url"]).hostname.split(".")[-2:])
    pages, seen = [{"kind": "home", **home}], {home["url"].rstrip("/")}
    links = [(u, t) for u, t in home["links"] if (urlparse(u).hostname or "").endswith(domain)
             and not re.search(r"\.(pdf|jpg|png|zip)$|mailto:|tel:", u, re.I)]
    for kind, pattern in PAGE_GROUPS.items():
        found = [u for u, t in links if re.search(pattern, urlparse(u).path + " " + t, re.I) and u.rstrip("/") not in seen]
        found.sort(key=len)
        for url in list(dict.fromkeys(found))[:2 if kind in ("careers", "about") else 1]:
            page = fetch(url)
            seen.add(url.rstrip("/"))
            if page and page["text"]:
                pages.append({"kind": kind, **page})
    return pages


CANTEEN_WORDS = re.compile(r"kantine|betriebsrestaurant|mitarbeiterrestaurant|personalrestaurant|betriebscasino|canteen|(staff|employee|company) restaurant", re.I)
LINK_VALUE = [(r"benefit|ausbildung|azubi|vorteile|arbeiten.?bei|als.?arbeitgeber|warum|wir.?bieten|kultur|culture", 4),
              (r"karriere|career", 3), (r"standort|location|niederlassung|filial", 3), (r"kontakt|contact", 1),
              (r"/(en|fr|es|it|nl|pl|cz|at|ch)(-[a-z]{2})?/|/jobs?/.*\d{3}|stellenangebot|datenschutz|privacy|login|shop|produkt|product", -5)]


def deep_read(company, pages, most=12):
    """Follow the links most likely to mention a canteen or describe the local site. Returns extra sources."""
    if not pages:
        return []
    domain = ".".join(urlparse(pages[0]["url"]).hostname.split(".")[-2:])
    city = re.compile("|".join(re.escape(n) for n in company["city_names"]), re.I)
    queue, seen, read, extra = {}, {p["url"].rstrip("/") for p in pages}, list(pages), []

    def add_links(page):
        for url, text in page.get("links") or []:
            host, key = urlparse(url).hostname or "", url.rstrip("/")
            if not (host == domain or host.endswith("." + domain)) or key in seen or re.search(r"\.(pdf|jpe?g|png|zip|ics)$|^(mailto|tel):", url, re.I):
                continue
            hay = urlparse(url).path + " " + host + " " + text
            queue[key] = max(queue.get(key, -99), 5 * bool(city.search(hay)) + sum(v for p, v in LINK_VALUE if re.search(p, hay, re.I)))
    for p in pages:
        add_links(p)
    for _ in range(most):
        if not queue or max(queue.values()) < 3:
            break
        url = max(queue, key=lambda k: (queue[k], -len(k)))
        queue.pop(url)
        seen.add(url)
        page = fetch(url)
        if page and page["text"]:
            read.append(page)
            add_links(page)
            if city.search(urlparse(page["url"]).path) and sum(e["kind"] == "location" for e in extra) < 2:
                extra.append({"kind": "location", **page})
    for page in read:
        hits = [page["text"][max(0, m.start() - 250):m.end() + 250] for m in CANTEEN_WORDS.finditer(page["text"])]
        if hits and sum(e["kind"] == "canteen" for e in extra) < 3:
            extra.append({"kind": "canteen", "url": page["url"], "text": " ... ".join(hits[:4])})
    return extra


def enrich(company):
    company["pages"] = []
    try:
        company["website"] = company.get("website") or find_website(company)
        if company["website"]:
            pages = read_site(company["website"])
            company["pages"] = [{"kind": p["kind"], "url": p["url"], "text": p["text"]} for p in pages + deep_read(company, pages)]
    except Exception as e:  # one broken website must not stop the run
        log(f"   ! {company['name']}: website skipped ({e!r:.100})")
        company.setdefault("website", "")
    return company
