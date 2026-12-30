"""Step 5: fixed scoring formula. No AI here: the same facts always give the same score."""
import re
from datetime import date

BUYER = re.compile(r"\bhr\b|human|people|personal(?!ly)|\boffice\b|workplace|facility|empfang|einkauf|procurement|kaufmännisch|"
                   r"benefit", re.I)
RECRUITER = re.compile(r"recruit|talent|bewerb|job ad|personalgewinnung|stellenanzeige", re.I)
NOT_BUYER = re.compile(r"rechtsanw|\blaw|attorney|vertrieb|sales|marketing|kundenservice|customer", re.I)
REAL_DATE = re.compile(r"20\d\d(-\d\d){0,2}")
NOTHING_FOUND = re.compile(r"^no\b|\bno (news|move|relocation|evidence|recent)|not (found|verified|confirmed)|unconfirmed|could not", re.I)
GROUP_LEVEL = re.compile(r"vorstand|board|chief|\bc[ehf]o\b|geschäftsführ|managing director|vice president", re.I)
FIT_ORDER = ["yes", "likely", "check", "no"]   # best leads first
MANAGEMENT = re.compile(r"geschäftsführ|vorstand|managing|ceo|cfo|chief|finan|director|inhaber|partner|prokur|leiter|leitung|head", re.I)


def age_days(text, today):
    m = re.match(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", text or "")
    if not m:
        return None
    try:
        return max(0, (today - date(int(m[1]), int(m[2] or 7), int(m[3] or 15))).days)
    except ValueError:
        return None


def based_here(company, facts):
    """The first postcode in the Impressum settles where the head office is. Claude's reading is only the fallback."""
    for page in company.get("pages") or []:
        if page["kind"] == "impressum":
            codes = re.findall(r"(?<!\d)\d{5}(?!\d)", page["text"])
            if codes:
                return codes[0] in company["local_plz"]
    return facts["head_office_here"]


def headcount(company, facts, web):
    """Best available evidence first. Returns value, confidence, what it is based on, source link."""
    site, total = facts["headcount_site"], facts["headcount_total"]
    hand = company.get("hand") or {}
    if hand.get("headcount") and hand["scope"] == "site":
        return hand["headcount"], "high", "site figure, looked up by hand", hand["source"]
    if hand.get("scope") == "unknown":   # a person checked it: the published figure says nothing about this site
        return None, "unknown", "", ""
    w = (web or {}).get("headcount") or {}
    check = (web or {}).get("site_check") or {}
    if site["value"]:
        return site["value"], "high", "site figure on company page or job ad", site["url"]
    local = check.get("site_headcount")
    if local:
        return local["value"], "medium" if local["verified"] else "low", "site figure from web search" + ("" if local["verified"] else ", page not verified"), local["url"]
    named = company.get("named") or {}
    if named.get("headcount") and named["scope"] == "site":
        return named["headcount"], "medium" if named["verified"] else "low", "site figure from web search" + ("" if named["verified"] else ", page not verified"), named["url"]
    if w.get("value") and w.get("quote") and w["scope"] == "site":
        return w["value"], "medium" if w["verified"] else "low", "site figure from web search" + ("" if w["verified"] else ", page not verified"), w["url"]
    if hand.get("headcount"):   # a company-wide figure only counts if nothing is known about the site itself
        average = hand["scope"] == "average"
        return hand["headcount"], "low" if average else "medium", \
            ("average per location" if average else "company total") + ", looked up by hand", hand["source"]
    if total["value"] and facts["single_location"]:
        return total["value"], "medium", "company total, single location", total["url"]
    staff, sites = check.get("germany_headcount"), check.get("germany_locations")
    if staff and sites and sites["value"] > 1:
        return round(staff["value"] / sites["value"]), "low", f"average: {staff['value']} employees in Germany / {sites['value']} locations", staff["url"]
    if total["value"] and facts["locations"]["value"]:
        n = facts["locations"]["value"]
        return round(total["value"] / n), "low", f"average: {total['value']} employees / {n} locations", total["url"]
    known, known_url = (total["value"], total["url"]) if total["value"] else \
        (w["value"], w["url"]) if w.get("value") and w.get("quote") and w["scope"] == "total" else (named["headcount"], named["url"]) if named.get("headcount") else (None, "")
    if known and known <= 1500 and based_here(company, facts):
        return known, "low", "estimate: company total, head office here (upper limit)", known_url
    return None, "unknown", "", ""


def company_total(company, facts, web):
    w = (web or {}).get("headcount") or {}
    return facts["headcount_total"]["value"] or (w.get("value") if w.get("scope") == "total" else None) or \
        ((company.get("named") or {}).get("headcount") if (company.get("named") or {}).get("scope") == "company" else None)


def pick_contact(contacts, total, cfg):
    """HR or office lead first, then management, then a recruiter. Boards of large groups rank last."""
    order = ["buyer", "management", "recruiter", "group_board"]

    def kind(c):
        if RECRUITER.search(c["role"]):
            return "recruiter"
        if c.get("local"):
            return "buyer" if BUYER.search(c["role"]) and not NOT_BUYER.search(c["role"]) else "management"
        if (total or 0) >= cfg["group_board_from"] and GROUP_LEVEL.search(c["role"]):
            return "group_board"
        if BUYER.search(c["role"]) and not NOT_BUYER.search(c["role"]):
            return "buyer"
        if MANAGEMENT.search(c["role"]):
            return "group_board" if (total or 0) >= cfg["group_board_from"] else "management"
        return None
    usable = [c for c in contacts if kind(c)]
    if not usable:
        return None, "none"
    best = min(usable, key=lambda c: order.index(kind(c)))
    return best, kind(best)


def collect_signals(company, facts, web, cfg):
    s, found = cfg["scoring"]["signals"], {}

    def add(kind, summary, when, url):
        found.setdefault(kind, []).append({"type": kind, "summary": summary, "date": when, "url": url})

    title, skip = re.compile(cfg["office_hr_title_regex"], re.I), re.compile(cfg["office_hr_exclude_regex"], re.I)
    for ad in company["ads"]:
        if title.search(ad["title"]) and not skip.search(ad["title"]):
            add("office_hr_hiring", f"Hiring: {ad['title']}", ad["date"], ad["url"])
    if company["local_ads"] >= s["growth_min_local_ads"]:
        newest = max((a["date"] or "" for a in company["ads"]), default="")
        add("headcount_growth", f"{company['local_ads']} open local job ads", newest, company["ads"][0]["url"])
    for f in facts["signals"]:
        if NOTHING_FOUND.search(f["summary"]):
            continue
        add(f["type"], f["summary"], f["date"] or f.get("source_date"), f["url"])
    move = (web or {}).get("office_move") or {}
    if (move.get("summary") and move.get("verified") and REAL_DATE.fullmatch(move.get("date") or "")
            and move["date"] >= "2025" and not NOTHING_FOUND.search(move["summary"])):
        add("office_move", move["summary"], move["date"], move["url"])
    return found


def score(company, facts, web, cfg, today=None):
    today, s = today or date.today(), cfg["scoring"]
    points, notes, excluded = {}, [], ""

    size, confidence, basis, size_url = headcount(company, facts, web)
    total = company_total(company, facts, web)
    h = s["headcount"]
    if size is None:
        points["headcount"] = h["max_points"] * h["unknown_share"]
        if total and total < h["minimum"]:
            excluded = f"only {total} employees in total"
    elif size < h["minimum"]:
        points["headcount"] = 0
        if basis.startswith(("estimate", "average")) or "not verified" in basis:
            notes.append("site may be under 50 people: check")
        else:
            excluded = f"only {size} employees on site"
    else:
        share = next(b[2] for b in h["bands"] if b[0] <= size <= b[1])
        points["headcount"] = h["max_points"] * share * h["confidence"][confidence]

    wc = (web or {}).get("canteen") or {}
    status, canteen_url = facts["canteen"]["status"], facts["canteen"].get("url", "")
    if status in ("unknown", "some_sites") and wc.get("status") in ("yes", "none_stated") and wc.get("verified"):
        status, canteen_url = wc["status"], wc["url"]
    elif status in ("unknown", "some_sites") and wc.get("status") == "yes" and wc.get("quote"):
        status, canteen_url = "reported", wc["url"]  # do not ignore bad news just because the page was blocked
    if status == "unknown":
        meal = facts["meal_benefit"]
        status, canteen_url = ("meal_benefit", meal["url"]) if meal["value"] else ("no_evidence", "")
    if (company.get("hand") or {}).get("canteen"):
        status, canteen_url = company["hand"]["canteen"], company["hand"].get("canteen_source") or company["hand"].get("source", "")
    points["canteen"] = s["canteen"]["max_points"] * s["canteen"]["shares"][status]
    points["industry"] = s["industry"]["max_points"] * s["industry"]["shares"][facts["industry"]]
    onsite = (company.get("hand") or {}).get("onsite_work") or facts["onsite_work"]["level"]
    points["onsite_work"] = s["onsite_work"]["max_points"] * s["onsite_work"]["shares"][onsite]

    signals, raw = collect_signals(company, facts, web, cfg), 0
    best_signals = []
    for kind, items in signals.items():
        def value(item):
            age = age_days(item["date"], today)
            fresh = s["signals"]["undated_share"] if age is None else 0.5 ** (age / s["signals"]["half_life_days"])
            return s["signals"]["points"][kind] * fresh
        top = max(items, key=value)
        raw += value(top)
        best_signals.append({**top, "points": round(value(top), 1)})
    points["signals"] = min(s["signals"]["max_points"], raw)

    site_check = (web or {}).get("site_check") or {}
    people = facts["contacts"] + ([{**site_check["contact"], "local": True}] if site_check.get("contact") else [])
    contact, contact_kind = pick_contact(people, total, s["contact"])
    contact_kind = (company.get("hand") or {}).get("contact_kind") or contact_kind
    points["contact"] = s["contact"]["max_points"] * s["contact"]["shares"][contact_kind]

    excluded = (company.get("hand") or {}).get("exclude") or excluded
    if facts["organisation"] != "company":
        excluded = excluded or facts["organisation"].replace("_", " ")
    total_score = sum(points.values())
    if status in ("yes", "reported") and total_score > s["canteen"]["cap_if_yes"]:
        total_score = s["canteen"]["cap_if_yes"]
        notes.append("capped: has a canteen")

    # Does it fit the ideal customer? Leads that clearly fit are listed first.
    if status in ("yes", "reported"):
        fit = "no: canteen"
    elif status == "some_sites":
        fit = "check: canteen at some sites"
    elif size and size < h["minimum"]:
        fit = "check: may be too small"
    elif size and basis.startswith("average"):
        fit = "likely"      # national company: only an average per location is known
    elif size:
        fit = "yes"
    else:
        fit = "check: local size unknown"

    hand = company.get("hand") or {}
    if hand:
        notes.append(f"hand-checked {hand.get('checked', '')}: {hand.get('source') or hand.get('canteen_source', '')}")
        if hand.get("note"):
            notes.append("VERIFY: " + hand["note"])

    best_signals.sort(key=lambda x: -x["points"])
    row = {
        "company": company["name"], "score": round(total_score, 1), "excluded": excluded, "fit": fit, "industry": facts["industry"],
        "description": facts["description"], "website": company["website"], "address": facts["site_address"]["value"] or (site_check.get("address") or {}).get("value") or company["address"],
        "headcount_site": size, "headcount_confidence": confidence, "headcount_basis": basis, "headcount_source": size_url,
        "headcount_total": total, "canteen": status, "canteen_source": canteen_url,
        "onsite_work": onsite,
        "contact_name": contact["name"] if contact else "", "contact_role": contact["role"] if contact else "", "contact_kind": contact_kind,
        "contact_source": contact["url"] if contact else "",
        "signals": best_signals, "points": {k: round(v, 1) for k, v in points.items()},
        "notes": notes, "rejected_facts": facts["rejected"],
    }
    row.update({k: hand[k] for k in ("address", "contact_name", "contact_role", "contact_kind") if hand.get(k)})
    if hand.get("contact_name"):
        row["contact_source"] = hand.get("contact_source") or hand["source"]
    return row
