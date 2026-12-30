"""Small local service so n8n can start the lead engine. Only reachable from this Mac.

POST http://127.0.0.1:8765/run     {"city": "Leipzig", "radius_km": 20, "limit": 30}
POST http://127.0.0.1:8765/claude  {"leads": [...]}   adds "why_contact"
POST http://127.0.0.1:8765/clay    {"leads": [...]}   adds "clay_check"
POST http://127.0.0.1:8765/outreach/prepare  {"leads": [...], "extra": ""}   facts and a fake address per company for Lemlist
POST http://127.0.0.1:8765/outreach/check    {"leads": [...]}                Python and Claude check what Lemlist wrote
POST http://127.0.0.1:8765/outreach/reply    {"company": "", "reply": "", "messages": [...]}   sorts a reply and drafts the answer
GET  http://127.0.0.1:8765/call              the page for a simulated call with the AI voice agent
POST http://127.0.0.1:8765/voice/summary     {"call": {...}, "messages": [...]}   Claude turns a call into status, next step and summary
Build 3, creative engine:
POST /creative/briefs  {"leads": [...], "city": "", "batch": 1}  or {"source": "saved", "city": "", "batch": 2}   one brief per Top-10 company
POST /creative/make    {"brief": {...}, "city": "", "formats": ["image", "carousel", "video"]}               finished creatives + quality check
POST /creative/one     {"form": {persona, angle, hook, format, ...}, "city": ""}                            one brief typed into the form
POST /creative/finish  {"city": "", "batch": 1}     creatives.csv and index.html in the batch folder
POST /creative/test    {"city": "", "batch": 1}     MOCKED test results and the winner ranking
POST /creative/next    {"city": "", "batch": 1}     briefs for the next batch, built from the winners
Build 4, inbound leads from the public calculator (the Cloudflare key stays in .env, not in n8n):
POST /inbound/pending  {}                                  new leads waiting in Cloudflare D1
POST /inbound/process  {"leads": [...]}                    match with Build 1, rating, Claude's note, follow-up email
POST /inbound/stop     {"lead_ids": [...], "messages": [...]}   Build 2 messages to stop for companies that came inbound
POST /inbound/ack      {"ids": [...]}                      tells Cloudflare the leads are in the CRM
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import yaml

import run as engine
import requests

from leadengine import creatives, inbound, outreach, voice
from leadengine.replies import sort_reply
from leadengine.partners import clay_check, why_contact

PORT = 8765
busy = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body):
        self.send(code, "application/json; charset=utf-8", json.dumps(body, ensure_ascii=False).encode())

    def send(self, code, kind, data):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def local_only(self):
        return (self.headers.get("Host") or "").split(":")[0] in ("127.0.0.1", "localhost")

    def do_GET(self):
        if self.path == "/health" and self.local_only():
            return self.reply(200, {"ok": True, "busy": busy.locked()})
        if self.path == "/call" and self.local_only():
            return self.send(200, "text/html; charset=utf-8", (engine.ROOT / "leadengine" / "call.html").read_bytes())
        if self.path == "/voice/companies" and self.local_only():
            return self.reply(200, [{"lead_id": r["lead_id"], "company": r["company"], "city": r["city"], "live": r["live"]} for r in voice.companies()])
        if self.path.startswith("/voice/result/") and self.local_only():
            try:
                return self.reply(200, json.loads(voice.call_file(self.path.rsplit("/", 1)[1], ".result.json").read_text()))
            except (ValueError, OSError):
                pass
        self.reply(404, {"error": "not found"})

    def top_leads(self, body):
        leads = [r for r in body.get("leads") or [] if r.get("lead_id")][:10]
        try:
            if self.path == "/clay":
                leads = clay_check(leads)
            elif leads:
                leads = why_contact(leads, yaml.safe_load((engine.ROOT / "config.yaml").read_text())["models"]["discover"])
        except Exception as e:   # the leads are already saved, so an extra step must not fail the run
            engine.log(f"   ! {self.path}: skipped ({e!r:.140})")
        self.reply(200, {**body, "leads": leads})

    def outreach(self, body):
        leads = [r for r in body.get("leads") or [] if r.get("lead_id")][:10]
        try:
            if self.path.endswith("prepare"):
                return self.reply(200, {"leads": outreach.prepare(leads, str(body.get("extra") or "")[:300])})
            model = yaml.safe_load((engine.ROOT / "config.yaml").read_text())["models"]["discover"]
            if self.path.endswith("reply"):
                return self.reply(200, sort_reply(body["company"], str(body["reply"])[:4000], body["messages"], model))
            top = set(body.get("top") or [])
            messages = outreach.check_all(leads, top, model)
            self.reply(200, {"messages": messages, "missing": sorted(top - {m["lead_id"] for m in messages})})
        except Exception as e:
            engine.log(f"   ! {self.path}: {e!r:.200}")
            self.reply(500, {"error": str(e)[:300]})

    def voice(self, body):
        try:
            if self.path.endswith("listen"):
                return self.reply(200, voice.listen(body["url"]))
            if self.path.endswith("scripted"):
                return self.reply(200, voice.scripted(body["lead_id"]))
            if self.path.endswith("mock"):
                return self.reply(200, voice.mock(body.get("city"), body.get("leads") or []))
            if self.path.endswith("start"):
                return self.reply(200, voice.start(body["lead_id"], body.get("language")))
            if self.path.endswith("finish"):
                return self.reply(200, voice.finish(body))
            model = yaml.safe_load((engine.ROOT / "config.yaml").read_text())["models"]["discover"]
            self.reply(200, voice.summarise(body["call"], body.get("messages") or [], model))
        except Exception as e:
            engine.log(f"   ! {self.path}: {e!r:.200}")
            self.reply(500, {"error": str(e)[:300] or "failed"})

    def creative(self, body):
        try:
            city = str(body.get("city") or "Nürnberg").strip()[:60]
            model = yaml.safe_load((engine.ROOT / "config.yaml").read_text())["models"]["discover"]
            batch = body.get("batch") or 1
            if self.path.endswith("briefs"):
                if body.get("source") == "saved":
                    return self.reply(200, {"briefs": creatives.saved_briefs(city, batch)})
                leads = [{k: v for k, v in l.items() if k != "contact_name"} for l in body.get("leads") or [] if l.get("lead_id")][:10]
                return self.reply(200, {"briefs": creatives.briefs(leads, city, model, batch)})
            if self.path.endswith("make"):
                try:
                    return self.reply(200, {"creatives": creatives.make(body["brief"], city, body.get("formats") or creatives.FORMATS, model)})
                except Exception as e:                    # one failed brief must not stop the other nine
                    engine.log(f"   ! {body.get('brief', {}).get('brief_id')}: {e!r:.300}")
                    return self.reply(200, {"creatives": [], "error": f"{body.get('brief', {}).get('brief_id')}: {str(e)[:250]}"})
            if self.path.endswith("one"):
                form = body.get("form") or {}
                fmt = str(form.get("format") or "").lower()
                formats = [f for f in creatives.FORMATS if f in fmt] or list(creatives.FORMATS)
                brief = creatives.custom_brief({k: str(form.get(k) or "")[:300] for k in ("persona", "angle", "angle_id", "hook", "character", "tone")}, city)
                rows = creatives.make(brief, city, formats, model, batch="custom")
                return self.reply(200, {"creatives": rows, "summary": creatives.finish(city, "custom")})
            if self.path.endswith("finish"):
                return self.reply(200, creatives.finish(city, batch))
            if self.path.endswith("test"):
                return self.reply(200, creatives.test(city, batch, float(body.get("budget") or 100), body.get("only")))
            return self.reply(200, {"briefs": creatives.next_batch(city, batch, model)})
        except Exception as e:
            engine.log(f"   ! {self.path}: {e!r:.300}")
            self.reply(500, {"error": str(e)[:300] or "failed"})

    def inbound(self, body):
        try:
            if self.path.endswith(("pending", "ack")):
                url = inbound.PAGE + "api/" + self.path.rsplit("/", 1)[1]
                head = {"Authorization": f"Bearer {inbound.env('BUILD4_TOKEN')}"}
                r = (requests.get(url, headers=head, timeout=20) if self.path.endswith("pending")
                     else requests.post(url, headers=head, json={"ids": [str(i) for i in body.get("ids") or []][:50]}, timeout=20))
                r.raise_for_status()
                return self.reply(200, r.json())
            if self.path.endswith("stop"):
                return self.reply(200, {"stop": inbound.stop_messages(body.get("lead_ids") or [], body.get("messages") or [])})
            model = yaml.safe_load((engine.ROOT / "config.yaml").read_text())["models"]["discover"]
            done = [inbound.process(l, model) for l in (body.get("leads") or [])[:25]]
            return self.reply(200, {"inbound": [d["inbound"] for d in done], "leads": [d["lead"] for d in done],
                                    "emails": [{**d["email"], "inbound_id": d["inbound"]["inbound_id"]} for d in done],
                                    "stop_lead_ids": [d["stop_outreach_for"] for d in done if d["stop_outreach_for"]],
                                    "ids": [d["inbound"]["inbound_id"] for d in done]})
        except Exception as e:
            engine.log(f"   ! {self.path}: {e!r:.300}")
            self.reply(500, {"error": str(e)[:300] or "failed"})

    def save_audio(self):
        """The recording stays on this Mac."""
        size = int(self.headers.get("Content-Length") or 0)
        if not self.local_only() or self.headers.get("X-Call") is None or not 0 < size < 60_000_000:
            return self.reply(404, {"error": "not found"})
        try:
            path = voice.call_file(self.headers["X-Call"], ".wav")
        except ValueError:
            return self.reply(400, {"error": "unknown call"})
        path.write_bytes(self.rfile.read(size))
        self.reply(200, {"file": f"output/calls/{path.name}"})

    def do_POST(self):
        if self.path == "/voice/audio":
            return self.save_audio()
        # The JSON requirement stops other websites open in the browser from triggering runs
        if self.path not in ("/run", "/claude", "/clay", "/outreach/prepare", "/outreach/check", "/outreach/reply", "/voice/listen", "/voice/mock", "/voice/scripted", "/voice/start", "/voice/finish", "/voice/summary", "/creative/briefs", "/creative/make", "/creative/one", "/creative/finish", "/creative/test", "/creative/next", "/inbound/pending", "/inbound/process", "/inbound/stop", "/inbound/ack") or not self.local_only() or "application/json" not in (self.headers.get("Content-Type") or ""):
            return self.reply(404, {"error": "not found"})
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 500_000)) or b"{}")
            if self.path.startswith("/outreach/"):
                return self.outreach(body)
            if self.path.startswith("/voice/"):
                return self.voice(body)
            if self.path.startswith("/creative/"):
                return self.creative(body)
            if self.path.startswith("/inbound/"):
                return self.inbound(body)
            if self.path != "/run":
                return self.top_leads(body)
            city = str(body.get("city") or "").strip()[:80] or None
            radius = min(100, max(1, int(body.get("radius_km") or 25)))
            limit = min(300, max(1, int(body.get("limit") or 215)))
        except (ValueError, TypeError, AttributeError):
            return self.reply(400, {"error": "city, radius_km and limit are not valid"})
        if not busy.acquire(blocking=False):
            return self.reply(409, {"error": "a run is already in progress"})
        try:
            self.reply(200, engine.run(city, radius, limit))
        except (Exception, SystemExit) as e:
            engine.log(f"Run failed: {e!r}")
            self.reply(500, {"error": str(e)})
        finally:
            busy.release()


if __name__ == "__main__":
    print(f"Lead engine service on http://127.0.0.1:{PORT} (stop with Ctrl+C)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
