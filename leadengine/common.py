"""Shared helpers: cached HTTP, name matching, and the Claude Code call."""
import hashlib
import json
import re
import subprocess
import tempfile
import threading
import time
import unicodedata
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
UA = "Mozilla/5.0 (compatible; lead-research-prototype/0.1)"
class PlanLimit(RuntimeError):
    """The Claude plan's usage limit was reached."""


_usage_lock = threading.Lock()
USAGE = {"calls": 0, "failed": 0, "list_price_usd": 0.0}


def log(message):
    print(message, flush=True)


def cached(kind, key, make, max_age_days=7):
    """Return a saved result if it is fresh, otherwise make and save it."""
    path = CACHE / kind / (hashlib.sha1(key.encode()).hexdigest() + ".json")
    if path.exists() and time.time() - path.stat().st_mtime < max_age_days * 86400:
        return json.loads(path.read_text())
    value = make()
    if value is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps(value, ensure_ascii=False))
        tmp.replace(path)
    return value


def http_json(url, params=None, headers=None, data=None, tries=3):
    for attempt in range(tries):
        try:
            r = requests.request("POST" if data else "GET", url, params=params, data=data,
                                 headers={"User-Agent": "lead-research-prototype/0.1", **(headers or {})}, timeout=90)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (400, 403, 404):
                return None
        except (requests.RequestException, ValueError):
            pass
        time.sleep(2 * (attempt + 1))
    return None


LEGAL = (r"\b(gmbh|mbh|ag|se|kg|kgaa|ohg|ug|e\.? ?v\.?|e\.? ?g\.?|a\.? ?g\.?|co|inc|ltd|holding|deutschland|germany|"
         r"group|gruppe|niederlassung|standort|hauptverwaltung|haftungsbeschränkt|stbg|wpg|partg|mbb)\b\.?")


def plain(text):
    text = unicodedata.normalize("NFKC", text or "").lower()
    return re.sub(r"\s+", " ", text).strip()


def core_name(name, city=""):
    """'noris network AG Standort Nürnberg' -> 'noris network'"""
    n = re.sub(r"\(.*?\)", " ", plain(name)).replace("&", " ")
    n = re.sub(LEGAL, " ", n)
    if city:
        n = re.sub(rf"\b{re.escape(plain(city))}\b", " ", n)
    n = re.sub(r"[^a-z0-9äöüß]+", " ", n).strip()
    return n or plain(name)


def claude_json(prompt, stdin, schema, model, tools="", timeout=240):
    """One Claude Code call on the user's plan. Page text goes in as data, never as a command."""
    cmd = ["claude", "-p", prompt, "--model", model, "--tools", tools, "--strict-mcp-config",
           "--output-format", "json", "--json-schema", json.dumps(schema)]
    if tools:
        cmd += ["--allowedTools", tools]
    for attempt in range(2):
        try:
            p = subprocess.run(cmd, input=stdin, capture_output=True, text=True,
                               timeout=timeout, cwd=tempfile.gettempdir())
            out = json.loads(p.stdout)
        except (subprocess.TimeoutExpired, ValueError):
            out = {"is_error": True, "result": "timeout or unreadable reply"}
        with _usage_lock:
            USAGE["calls"] += 1
            USAGE["list_price_usd"] += out.get("total_cost_usd") or 0
        if not out.get("is_error") and out.get("structured_output"):
            return out["structured_output"]
        message = str(out.get("result"))[:160]
        if "limit" in message.lower():
            raise PlanLimit(f"Claude plan limit reached: {message}. Finished work is saved; run again later.")
        time.sleep(3)
    with _usage_lock:
        USAGE["failed"] += 1
    log(f"   ! Claude call failed: {message}")
    return None
