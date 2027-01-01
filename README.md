# Bella&Bona – AI Growth Intern case study

Four automations that find, reach and win office-lunch customers in a new city (example: **Nürnberg**), built only with free tools.
Every build is its own n8n workflow. Python does the heavy work on a local service; Claude (Pro plan, through Claude Code) reads, writes and checks.

| | Link |
|---|---|
| Demo video | https://www.loom.com/share/d2abb668eb83417c86b30b383a23ae24 |
| Numbers page and 30-day plan | [`plan/numbers_30_day_plan.pdf`](plan/numbers_30_day_plan.pdf) (source: [HTML](plan/numbers_30_day_plan.html)) |
| CRM (Google Sheet, read only) | https://docs.google.com/spreadsheets/d/1RHSIYCmK0Vsz-V86mjilx9Box4-56Vho5o7YCXP9iyQ/edit?usp=sharing |
| Build 4 lead magnet (live) | https://kantine-oder-lieferung.bb-fallstudie.workers.dev |
| n8n workflows (import into any n8n) | [`n8n/`](n8n/) |
| How it was built (AI session transcript, Claude Code) | [`docs/session_transcript.md`](docs/session_transcript.md) |

**Nothing was sent to any company.** Emails go only to a test inbox, Lemlist sequences use fake addresses, the voice agent runs as a browser call
with me as the prospect, and no ad was published. Mocked parts are labelled `MOCK` in the data and listed under [What is mocked](#what-is-mocked).

---

## Build 1 – Lead engine: find and score companies
**Workflow:** [`n8n/build1_lead_engine.json`](n8n/build1_lead_engine.json) · **Code:** [`run.py`](run.py), [`leadengine/`](leadengine/) · **Settings:** [`config.yaml`](config.yaml)

Start: n8n form (city, radius, number of companies) or automatically every Monday at 7:00.

1. **Find:** OpenStreetMap Nominatim (city → coordinates), the public job board of the Bundesagentur für Arbeit (job ads in 5 word groups:
   office/HR hiring, meal allowance, canteen, office move, target industries), Claude Sonnet with web search (employers in 10 industries, each with
   a quote and a source link) and OpenStreetMap Overpass (named offices around the city).
2. **Clean:** RapidFuzz merges duplicates; a list in `config.yaml` removes companies that are never customers (staffing agencies, caterers,
   public bodies, hospitals, schools, supermarkets); facts checked by hand in [`corrections.yaml`](corrections.yaml) always win.
3. **Read:** company websites (homepage, legal notice, careers, about, pages about the local site or a canteen), respecting `robots.txt`;
   Chrome (Playwright) only when a page comes back empty.
4. **Extract:** Claude Haiku turns page text into facts. **Every fact needs a quote, and Python throws away any fact whose quote is not in the
   source.** Gaps are filled with a web search; the best 90 get a second check (canteen first, then local headcount, address, contact).
5. **Score (no AI, 100 points, all in `config.yaml`):** local headcount 25 (below 50 people: excluded), no canteen 20, industry 10, office work 10,
   buying signals 30 (a signal loses half its value every 60 days), plus a fitting contact. A confirmed canteen caps the score at 45.
   Every part of the score has its own column (`pts_*`), every signal its source link.
6. **Out:** Google Sheets (tab `Leads`, updated by `lead_id`, the sales status is never overwritten), high scores to the `Alerts` tab
   (**Zapier** emails me), the top 10 get a note from Claude ("why contact them now"), a size check from **Clay**, and **Make** emails me the list.

Output: [`output/leads_nuernberg.csv`](output/leads_nuernberg.csv) (all companies with points and sources),
[`output/top50_nuernberg.csv`](output/top50_nuernberg.csv), [`output/top10_nuernberg.md`](output/top10_nuernberg.md).
Another city: type it into the form (example run: [`output/leads_leipzig.csv`](output/leads_leipzig.csv)).

## Build 2 – Outreach: sequences, voice agent, CRM, approval
**Workflow:** [`n8n/build2_complete.json`](n8n/build2_complete.json) · **Code:** [`leadengine/outreach.py`](leadengine/outreach.py),
[`leadengine/voice.py`](leadengine/voice.py), [`leadengine/replies.py`](leadengine/replies.py)

- For the top 10: Python collects the checked facts, **Lemlist** holds the sequence (fake addresses only), **Gemini** writes the messages,
  **Python rules and Claude** check and correct them (no invented facts, no claims beyond [`offer.yaml`](offer.yaml)).
- **Human approval:** nothing moves on until I approve it in an n8n form. Approved emails go only to my test inbox through **Make**;
  LinkedIn messages are marked "copy by hand".
- **AI voice agent:** Google's Gemini Live model in a browser call page (no phone number, so no company can be called). Claude turns the
  transcript into status, next step and summary, and n8n writes it into the CRM.
- **Replies:** a reply is sorted by Claude, an answer is drafted, the sequence of that company stops.

Output: [`output/outreach_nuernberg.md`](output/outreach_nuernberg.md), [`output/outreach_nuernberg.csv`](output/outreach_nuernberg.csv).

## Build 3 – Creative engine: brief in, finished ads out
**Workflow:** [`n8n/build3_creative_engine.json`](n8n/build3_creative_engine.json) · **Code:** [`leadengine/creatives.py`](leadengine/creatives.py),
angle library [`angles.yaml`](angles.yaml) · **Test plan:** [`output/creatives/TESTING_PLAN.md`](output/creatives/TESTING_PLAN.md)

- One brief (persona, angle, hook, format) per top-10 company → one story as **image, 5-slide carousel (PNG + PDF) and silent 15-second video**.
- Claude writes the story; **fixed Python rules** check it (no reviews, customers, superlatives, delivery claims, Sie-form, lengths).
- Claude also **designs the graphics** (flat vector art, the same character in every ad); a fixed template adds text, logo and button;
  Chrome renders the ads and records the video frame by frame; FFmpeg encodes it.
- **Quality check:** Claude looks at every finished ad; bad text is rewritten, bad graphics redrawn, up to 3 rounds; the rest is marked
  "needs human review". Then human approval, a (mocked) test, and the winners become the briefs of the next batch.
- Each batch folder has `creatives.csv` with angle, persona, hook, format and check result per ad, and `index.html` to view them.

Output: [`output/creatives/nuernberg_batch_1/`](output/creatives/nuernberg_batch_1/). **State:** B1-01 to B1-03 in the final design (9 ads, all passed
the check), B1-04 to B1-07 from the earlier version (AI pictures and voice), the batch was stopped on purpose before B1-08 to B1-10.
Earlier picture tests: [`output/creatives/svg_test/`](output/creatives/svg_test/), [`output/creatives/claude_test/`](output/creatives/claude_test/)
(comparison of both versions in `B1-01_comparison.json`).

## Build 4 – Inbound: lead magnet to CRM and follow-up
**Workflow:** [`n8n/build4_inbound_lead_magnet.json`](n8n/build4_inbound_lead_magnet.json) · **Page:** [`build4/`](build4/) · **Code:** [`leadengine/inbound.py`](leadengine/inbound.py)

- "Kantine oder Lieferung?" calculator on a public URL (Cloudflare Workers, free), with privacy page, spam trap and a limit of 5 entries per hour.
- The form saves name, company, email and headcount in Cloudflare D1; n8n picks new leads up every minute.
- Python qualifies them with fixed rules (headcount, region, company email, match with Build 1), Claude writes a note for sales, the lead goes
  into the CRM (tabs `Inbound` and `Leads`), Build 2 messages to that company stop, and Make sends the follow-up email
  (to the test inbox only; the tasting invitation only with consent, UWG §7).

---

## Tools
**Used:** n8n · Python · Claude (Pro plan via Claude Code: Sonnet and Haiku) · Bundesagentur für Arbeit job board API · OpenStreetMap
(Nominatim, Overpass) · Chrome/Playwright · FFmpeg · Google Sheets · Zapier · Make · Clay · Lemlist (trial) · Google Gemini (messages,
Gemini Live voice agent) · Cloudflare Workers + D1. All on free plans.

**Tried and dropped (Build 3 pictures and voice):** Cloudflare FLUX.2 klein and Gemini TTS (daily free limits too small for a batch),
Hugging Face Spaces (FLUX, Qwen3-TTS, Whisper: 5 free GPU minutes a day), NVIDIA FLUX.2 klein (its safety filter blocked every picture).

**Only proposed, not built:** real ad accounts (Meta, LinkedIn) for the creative test, a sending domain for real outreach emails, a phone
number for real voice calls.

## What is mocked
- Build 3 test results (ad spend, clicks, leads): labelled `MOCK`.
- Build 2: Lemlist uses fake addresses; emails go only to my test inbox; the voice call is a browser call with me as the prospect; the other
  companies' call results are mocked.
- Build 4: follow-up emails go only to my test inbox; the page carries a prototype note.
- Some approvals in the test runs were set by me during development, not by a sales team.

## Run it yourself
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./start_service.sh        # local service on 127.0.0.1:8765
./start_n8n.sh            # n8n on localhost:5678, then import the files in n8n/
.venv/bin/python run.py --city Leipzig --radius 20 --limit 30   # Build 1 without n8n
```
Needs Google Chrome and the Claude Code CLI (logged in). Build 4: `cd build4 && npm install && npx wrangler deploy`.

**Keys you need** (in a file `.env`, which is not in this repository): `CLAY_API_KEY`, `MAKE_WEBHOOK_URL`, `GEMINI_API_KEY`, `LEMLIST_API_KEY`,
`CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `BUILD4_TOKEN`, `FOLLOWUP_TEST_INBOX`. In the n8n files the Make webhook is replaced
by `YOUR_MAKE_WEBHOOK_URL`, and the Google Sheets login has to be connected again.
