"""Lead engine. Example: .venv/bin/python run.py --city Leipzig --radius 20 --limit 30"""
import argparse
import csv
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from leadengine.common import ROOT, USAGE, PlanLimit, core_name, log
from leadengine.enrich import clean_address, enrich
from leadengine.extract import check_canteen, check_site, extract, research
from leadengine.find import find_companies
from leadengine.score import FIT_ORDER, headcount, score

COLUMNS = ["rank", "company", "score", "fit", "industry", "headcount_site", "headcount_confidence", "headcount_total", "canteen",
           "onsite_work", "contact_name", "contact_role", "contact_kind", "signals", "pts_headcount", "pts_canteen", "pts_industry",
           "pts_onsite_work", "pts_signals", "pts_contact", "website", "address", "description", "headcount_basis",
           "headcount_source", "canteen_source", "contact_source", "signal_sources", "notes", "status"]


def slug(text):
    text = text.lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def website_domain(row):
    return re.sub(r"^https?://(www\.)?", "", row["website"]).split("/")[0]


def rank_key(row):
    """Clear fits first, then likely fits, then leads somebody has to check."""
    return bool(row["excluded"]), FIT_ORDER.index(row["fit"].split(":")[0]), -row["score"], row["company"]


def process(company, cfg):
    facts = extract(company, cfg["models"]["extract"])
    web = None
    # Web search only fills gaps: no website, no site headcount, or nothing known about a canteen
    worth_it = facts is None or (facts["organisation"] == "company" and facts["canteen"]["status"] != "yes")
    gaps = facts is None or not company["website"] or headcount(company, facts, None)[1] in ("unknown", "low") or facts["canteen"]["status"] == "unknown"
    if worth_it and gaps:
        web = research(company, cfg["models"]["research"])
        if web and web["website"] and not company["website"]:
            company["website"] = clean_address(web["website"])
            enrich(company)
            facts = extract(company, cfg["models"]["extract"]) or facts
    if facts is None:
        log(f"   - {company['name']}: no readable data")
        return None
    row = score(company, facts, web, cfg)
    log(f"   {row['score']:5.1f}  {row['company'][:45]:45}  {'EXCLUDED: ' + row['excluded'] if row['excluded'] else ''}")
    return company, facts, web, row


def safe_process(company, cfg, stop):
    """One company's failure never stops the others. A plan limit skips the rest but keeps finished work."""
    if stop:
        return None
    try:
        return process(company, cfg)
    except PlanLimit as e:
        stop.append(str(e))
    except Exception as e:
        log(f"   ! {company['name']}: skipped ({e!r:.140})")
    return None


def flat(rank, r):
    return {**r, "rank": rank, "status": "new", "notes": "; ".join(r["notes"]),
            "signals": " | ".join(f"{s['type']}: {s['summary']}" + (f" ({s['date']})" if s["date"] else "") for s in r["signals"]),
            "signal_sources": " | ".join(s["url"] for s in r["signals"]),
            **{"pts_" + k: v for k, v in r["points"].items()}}


def write_top10(path, city, rows):
    lines = [f"# Top 10 companies: {city}", ""]
    for i, r in enumerate(rows[:10], 1):
        size = f"{r['headcount_site']} on site ({r['headcount_confidence']} confidence; {r['headcount_basis']})" if r["headcount_site"] else "site headcount unknown"
        lines += [f"## {i}. {r['company']}: {r['score']} points", "", r["description"], "",
                  f"- **Size:** {size}", f"- **Canteen:** {r['canteen'].replace('_', ' ')}",
                  f"- **Contact:** {r['contact_name'] or 'not found'}{', ' + r['contact_role'] if r['contact_role'] else ''}",
                  "- **Points:** " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in r["points"].items())]
        lines += [f"- **Signal:** {s['summary']}{' (' + s['date'] + ')' if s['date'] else ''} [source]({s['url']})" for s in r["signals"]]
        lines.append("")
    path.write_text("\n".join(lines))


def run(city=None, radius=None, limit=None, config=ROOT / "config.yaml"):
    start = time.time()
    USAGE.update(calls=0, failed=0, list_price_usd=0.0)
    cfg = yaml.safe_load(Path(config).read_text())
    cfg["city"], cfg["radius_km"] = city or cfg["city"], int(radius or cfg["radius_km"])
    place, companies = find_companies(cfg, int(limit or cfg["max_companies"]))
    # "Nürnberg", "Nuernberg" and "Nuremberg" all count as the city
    umlauts = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
    for c in companies:
        c["city_names"] = sorted({cfg["city"].lower(), c["city"].lower(), c["city"].lower().translate(umlauts)})
    # Facts a person has checked always beat what the engine found
    path = ROOT / "corrections.yaml"
    for fix in (yaml.safe_load(path.read_text()) or [] if path.exists() else []):
        for c in companies:
            if core_name(c["name"], c["city"]).startswith(fix["company"].lower()) and fix.get("city") in (None, c["city"]):
                c["hand"] = {**c.get("hand", {}), **fix}   # several entries for one company add up, the last one wins
                c["website"] = fix.get("website") or c.get("website") or ""
    log("3. ENRICH    reading company websites")
    with ThreadPoolExecutor(cfg["workers"]["web"]) as pool:
        companies = list(pool.map(enrich, companies))
    log(f"             websites found for {sum(bool(c['website']) for c in companies)} of {len(companies)}")
    log("4-5. EXTRACT + SCORE")
    with ThreadPoolExecutor(cfg["workers"]["ai"]) as pool:
        stop = []
        done = [r for r in pool.map(lambda c: safe_process(c, cfg, stop), companies) if r]
        done.sort(key=lambda d: rank_key(d[3]))
        log(f"   Second check (canteen, then local site) for the best {min(len(done), cfg['double_check_top'])}")

        def double_check(item):
            company, facts, web, row = item
            if stop or row["excluded"] or row["canteen"] in ("yes", "reported"):
                return row
            web, new = dict(web or {}), row
            try:
                second = check_canteen(company, cfg["models"]["research"])
                if second:
                    web["canteen"] = second
                    new = score(company, facts, web, cfg)
                if new["canteen"] in ("yes", "reported"):
                    log(f"   {row['company'][:45]:45} canteen found")
                    return new
                gaps = (row["headcount_confidence"] != "high" or not facts["site_address"]["value"]
                        or row["contact_kind"] in ("none", "recruiter", "group_board"))
                if gaps:
                    web["site_check"] = check_site(company, cfg["models"]["research"])
                    new = score(company, facts, web, cfg)
                    log(f"   {row['company'][:45]:45} {row['fit'][:12]} -> {new['fit']}, {new['headcount_site'] or '?'} on site")
            except PlanLimit as e:
                stop.append(str(e))
            except Exception as e:
                log(f"   ! {row['company']}: second check skipped ({e!r:.120})")
            return new
        top = cfg["double_check_top"]
        rows = list(pool.map(double_check, done[:top])) + [d[3] for d in done[top:]]
    if stop:
        log(f"   !! INCOMPLETE: {stop[0]}")
    log(f"             {len(rows)} of {len(companies)} companies processed")

    # The same website means the same company, listed under two names
    rows.sort(key=rank_key)
    seen, unique = set(), []
    for r in rows:
        site = website_domain(r) or r["company"]
        if site not in seen:
            seen.add(site)
            unique.append(r)
    leads = [r for r in unique if not r["excluded"]]
    excluded = [r for r in unique if r["excluded"]]

    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    name = slug(place["name"])
    with open(out / f"leads_{name}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(flat(i, r) for i, r in enumerate(leads, 1))
    (out / f"leads_{name}.json").write_text(json.dumps({"leads": leads, "excluded": excluded}, ensure_ascii=False, indent=1))
    write_top10(out / f"top10_{name}.md", place["name"], leads)
    log(f"6. OUTPUT    {len(leads)} leads ({sum(r['fit'] == 'yes' for r in leads)} clear fits, {sum(r['fit'] == 'likely' for r in leads)} likely), {len(excluded)} excluded -> output/leads_{name}.csv")
    log(f"             {time.time() - start:.0f}s, {USAGE['calls']} Claude calls ({USAGE['failed']} failed), "
        f"worth ${USAGE['list_price_usd']:.2f} at API list price (covered by your plan)")
    # For n8n: a stable ID per company, and no "status", so a re-run never overwrites the sales team's status.
    # Only companies that fit go to the CRM sheet; the CSV keeps all of them, with the reason in "fit".
    # A company that is already in the sheet but no longer fits is sent once more, so its old score does not stay there.
    sent_path = ROOT / "cache" / f"sent_{name}.json"
    sent = json.loads(sent_path.read_text()) if sent_path.exists() else {}   # lead_id -> was in the Alerts tab
    payload = []
    for i, r in enumerate(leads + excluded, 1):
        lead_id = f"{name}:{website_domain(r) or slug(r['company'])}"
        fits = not r["excluded"] and r["fit"] in ("yes", "likely")
        if not fits and lead_id not in sent:
            continue
        row = {k: "" if v is None else v for k, v in flat(i, r).items() if k in COLUMNS and k != "status"}   # "" clears an old value
        if not fits:
            row["rank"] = ""
            row["fit"] = f"no: {r['excluded']}" if r["excluded"] else r["fit"]
        alert = fits and r["score"] >= cfg["alert_score"]
        payload.append({"lead_id": lead_id, "city": place["name"], **row, "is_alert": alert or sent.get(lead_id, False)})
        sent[lead_id] = alert or sent.get(lead_id, False)
    sent_path.parent.mkdir(exist_ok=True)
    sent_path.write_text(json.dumps(sent, indent=1))
    return {"city": place["name"], "count": len(payload), "leads": payload}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--city")
    p.add_argument("--radius", type=int)
    p.add_argument("--limit", type=int, help="number of companies to enrich")
    a = p.parse_args()
    run(a.city, a.radius, a.limit)
