"""Backup reader: opens a page in a real browser, only when the simple download came back almost empty."""
import threading
from collections import Counter
from urllib.parse import urlparse

from .common import UA, log

MAX_PER_SITE = 5
_slots, _count, _lock = threading.Semaphore(2), Counter(), threading.Lock()


def render(url, is_public):
    """Return (final address, html) or None. No tricks to get past blocks."""
    host = urlparse(url).hostname
    with _lock:
        _count[host] += 1
        if _count[host] > MAX_PER_SITE:
            return None
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:  # the engine still works without the backup
        return None

    def guard(route):
        u = urlparse(route.request.url)
        skip = route.request.resource_type in ("image", "media", "font")
        route.abort() if skip or u.scheme not in ("http", "https") or not is_public(u.hostname or "") else route.continue_()

    with _slots:
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                try:
                    page = browser.new_context(user_agent=UA, locale="de-DE", accept_downloads=False,
                                               service_workers="block").new_page()
                    page.route("**/*", guard)
                    answer = page.goto(url, wait_until="domcontentloaded", timeout=20000)
                    if not answer or answer.status != 200:
                        return None
                    try:
                        page.wait_for_load_state("networkidle", timeout=6000)
                    except Exception:
                        pass
                    return page.url, page.content()
                finally:
                    browser.close()
        except Exception as e:
            log(f"   ! browser backup failed for {host} ({type(e).__name__})")
            return None
