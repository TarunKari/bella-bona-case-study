"""Step 1-2: find employers from public job ads and OpenStreetMap, then merge and clean them."""
import base64
import math
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from rapidfuzz import fuzz

from .common import cached, core_name, http_json, log
from .discover import discover

JOBS = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/"
JOBS_KEY = {"X-API-Key": "jobboerse-jobsuche"}  # public key used by the job board's own website
AD_LINK = "https://www.arbeitsagentur.de/jobsuche/jobdetail/"


def locate(city):
    def make():
        hits = http_json("https://nominatim.openstreetmap.org/search",
                         {"q": f"{city}, Deutschland", "format": "json", "limit": 1, "accept-language": "de"})
        if not hits:
            return None
        return {"name": hits[0]["display_name"].split(",")[0], "lat": float(hits[0]["lat"]), "lon": float(hits[0]["lon"])}
    place = cached("place", city, make, 365)
    if not place:
        raise SystemExit(f"Could not find the city '{city}' in Germany.")
    return place


def search_jobs(place, radius, page=1, size=100, **query):
    params = {"wo": place["name"], "umkreis": radius, "size": size, "page": page, **query}
    return cached("jobs", repr(sorted(params.items())),
                  lambda: http_json(JOBS + "v6/jobs", params, JOBS_KEY), 2) or {}


def job_detail(ref):
    code = base64.b64encode(ref.encode()).decode()
    return cached("jobdetail", ref, lambda: http_json(JOBS + "v4/jobdetails/" + code, headers=JOBS_KEY), 14) or {}


def osm_offices(place, radius):
    query = (f'[out:json][timeout:80];nwr(around:{radius * 1000},{place["lat"]},{place["lon"]})'
             '["office"]["name"];out tags center;')

    def make():
        for host in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"):
            data = http_json(host, data={"data": query}, tries=2)
            if data and data.get("elements"):
                return data["elements"]
        return None
    return [e["tags"] for e in cached("osm", query, make, 30) or []]


def ad_address(ad):
    for loc in ad.get("stellenlokationen") or []:
        a = loc.get("adresse") or {}
        if a.get("strasse") and a.get("plz"):
            return f'{a["strasse"]} {a.get("hausnummer") or ""}'.strip() + f', {a["plz"]} {(a.get("ort") or "").split(",")[0]}'
    return ""


def find_companies(cfg, limit):
    place, radius = locate(cfg["city"]), cfg["radius_km"]
    log(f"1. FIND      {place['name']} + {radius} km")
    tasks = [(group, term, page) for group, g in cfg["search_terms"].items()
             for term in g["terms"] for page in range(1, g["pages"] + 1)]
    with ThreadPoolExecutor(cfg["workers"]["web"]) as pool:
        results = list(pool.map(lambda t: search_jobs(place, radius, t[2], was=t[1]), tasks))

    companies, ad_total = {}, set()
    for (group, _, _), res in zip(tasks, results):
        for ad in res.get("ergebnisliste") or []:
            if not ad.get("firma"):
                continue
            ad_total.add(ad["referenznummer"])
            c = companies.setdefault(core_name(ad["firma"], place["name"]),
                                     {"names": Counter(), "groups": defaultdict(set), "ads": {}, "osm": None})
            c["names"][re.sub(r"\s+", " ", ad["firma"]).strip()] += 1
            c["groups"][group].add(ad["referenznummer"])
            c["ads"][ad["referenznummer"]] = ad
    log(f"             {len(ad_total)} job ads from {len(companies)} employer names")

    # Merge spelling variants: "Rödl" / "Rödl Partner", "Baker Tilly" / "Baker Tilly Wirtschaftsprüfungs"
    merged = {}
    for key in sorted(companies, key=len):
        home = next((k for k in merged if fuzz.ratio(k, key) >= 92 or
                     (len(k) >= 6 and key.startswith(k + " "))), None)
        if home is None:
            merged[key] = companies[key]
            continue
        target = merged[home]
        target["names"] += companies[key]["names"]
        target["ads"].update(companies[key]["ads"])
        for g, refs in companies[key]["groups"].items():
            target["groups"][g] |= refs

    # Employers named by the web search join the list, with their own job ads if they have any
    named = discover(cfg, place)
    # Employers a person added by hand in corrections.yaml, only for their own city
    path = Path(__file__).resolve().parent.parent / "corrections.yaml"
    by_hand = [{"name": f["add"], "website": f.get("website") or "", "headcount": None, "scope": "", "verified": False, "url": f["source"], "quote": "", "by_hand": True}
               for f in (yaml.safe_load(path.read_text()) or [] if path.exists() else []) if f.get("add") and f.get("city") == place["name"]]
    if by_hand:
        log(f"             {len(by_hand)} employers added by hand")
    named = named + by_hand

    def own_ads(d):
        key, res = core_name(d["name"], place["name"]), search_jobs(place, radius, size=50, was=d["name"])
        return [a for a in res.get("ergebnisliste") or [] if a.get("firma") and
                (fuzz.ratio(core_name(a["firma"], place["name"]), key) >= 90 or core_name(a["firma"], place["name"]).startswith(key + " "))]
    with ThreadPoolExecutor(cfg["workers"]["web"]) as pool:
        for d, ads in zip(named, pool.map(own_ads, named)):
            key = core_name(d["name"], place["name"])
            home = next((k for k in merged if fuzz.ratio(k, key) >= 92 or (len(k) >= 6 and key.startswith(k + " "))
                         or (len(key) >= 6 and k.startswith(key + " "))), key)
            c = merged.setdefault(home, {"names": Counter(), "groups": defaultdict(set), "ads": {}, "osm": None})
            c["names"][d["name"]] += 0 if c["names"] else 1
            c["ads"].update({a["referenznummer"]: a for a in ads})
            c["groups"]["named"] |= {a["referenznummer"] for a in ads}
            if not c.get("named") or (d["headcount"] and not c["named"]["headcount"]):
                c["named"] = d

    offices = osm_offices(place, radius)
    local_plz = {t["addr:postcode"] for t in offices if re.fullmatch(r"\d{5}", t.get("addr:postcode") or "")}
    osm_index = {core_name(t["name"], place["name"]): t for t in offices}
    matched = 0
    for key, c in merged.items():
        c["osm"] = osm_index.get(key)
        matched += bool(c["osm"])
    log(f"             {len(offices)} OpenStreetMap offices, {matched} matched to hiring employers")

    exclude = re.compile(cfg["exclude_name_regex"], re.I)
    kept = {k: c for k, c in merged.items() if len(k) > 2 and not any(exclude.search(n) for n in c["names"])}
    log(f"2. CLEAN     {len(merged)} after merging, {len(kept)} after removing agencies, caterers and public bodies")

    def prior(c):
        g = c["groups"]
        n = len(c["ads"])  # very many ads usually means a national giant, not a 100-500 person office
        return (100 * bool((c.get("named") or {}).get("by_hand")) + 2 * math.log1p(min(n, 8)) - (3 if n > 20 else 0) + 3 * bool(g["office_hr_hiring"]) + 3 * bool(g["meal_benefit"])
                + (14 if (c.get("named") or {}).get("headcount") else 11 if c.get("named") else 0) + 1.5 * bool(g["office_move"]) + 2 * bool(g["industry"]) + 1 * bool(c["osm"]) - 3 * bool(g["canteen"]))
    ranked = sorted(kept.items(), key=lambda kv: (-prior(kv[1]), kv[0]))[:limit * 4]

    # Locally based firms advertise mostly here; national groups advertise everywhere
    def with_local_share(item):
        key, c = item
        name = c["names"].most_common(1)[0][0]
        c["local"] = search_jobs(place, radius, size=1, arbeitgeber=name).get("maxErgebnisse") or 0
        everywhere = cached("national", name, lambda: http_json(JOBS + "v6/jobs", {"arbeitgeber": name, "size": 1}, JOBS_KEY), 7) or {}
        c["share"] = min(1, c["local"] / everywhere["maxErgebnisse"]) if everywhere.get("maxErgebnisse") else 0.5
        return key, c
    with ThreadPoolExecutor(cfg["workers"]["web"]) as pool:
        ranked = list(pool.map(with_local_share, ranked))
    ranked.sort(key=lambda kv: (-(prior(kv[1]) + (4 * kv[1]["share"] if kv[1]["local"] >= 4 else 0 if kv[1].get("named") else -2)), kv[0]))

    chosen = []
    for key, c in ranked:
        if len(chosen) >= limit:
            break
        details = load_ads(c)
        # The job board marks temp-work and recruitment ads itself
        flagged = sum(bool(d.get("istArbeitnehmerUeberlassung") or d.get("istPrivateArbeitsvermittlung")) for d in details)
        if details and flagged * 2 > len(details):
            continue
        name = c["names"].most_common(1)[0][0]
        addresses = Counter(a for a in (ad_address(x) for x in c["ads"].values()) if a)
        osm = c["osm"] or {}
        if not addresses and osm.get("addr:street"):
            addresses[f'{osm["addr:street"]} {osm.get("addr:housenumber", "")}, {osm.get("addr:postcode", "")} {osm.get("addr:city", place["name"])}'] = 1
        chosen.append({
            "key": key, "name": name, "city": place["name"], "local_ads": max(c["local"], len(c["ads"])),
            "address": addresses.most_common(1)[0][0] if addresses else "",
            "named": c.get("named"), "local_plz": local_plz,
            "website_hints": [u for u in [(c.get("named") or {}).get("website")] if u] + [u for u in [osm.get("website"), osm.get("contact:website")] if u]
                             + [d["allianzpartnerUrl"] for d in details if d.get("allianzpartnerUrl")],
            "ads": [{"title": a.get("stellenangebotsTitel") or "", "date": a.get("datumErsteVeroeffentlichung"),
                     "url": AD_LINK + r} for r, a in c["ads"].items()],
            "ad_texts": [{"url": AD_LINK + d["referenznummer"], "title": d.get("stellenangebotsTitel") or "",
                          "date": d.get("datumErsteVeroeffentlichung"), "text": d.get("stellenangebotsBeschreibung") or ""}
                         for d in details],
        })
    log(f"             {len(chosen)} companies selected for enrichment")
    return place, chosen


def load_ads(company, most=4):
    """Full text of the most telling ads: canteen and meal mentions first, so bad news is not missed."""
    refs = []
    for group in ("canteen", "meal_benefit", "office_move", "office_hr_hiring", "industry", "named"):
        refs += [r for r in sorted(company["groups"][group]) if r not in refs][:2]
    return [d for d in (job_detail(r) for r in refs[:most]) if d.get("referenznummer")]
