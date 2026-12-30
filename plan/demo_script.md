# Demo video script: 15 minutes (target 14:40)

## Before you record
- Service and n8n running. **Do Not Disturb** on, other apps closed, browser zoom 125 %.
- Tabs in this order: 1 README · 2 n8n Build 1 · 3 Google Sheet · 4 `output/top10_nuernberg.md` · 5 n8n Build 2 · 6 call page `127.0.0.1:8765/call` ·
  7 `output/creatives/nuernberg_batch_1/index.html` · 8 n8n Build 3 · 9 Build 4 page · 10 n8n Build 4 executions · 11 Gmail · 12 `plan/numbers_30_day_plan.pdf`
- **Run the slow parts before recording**, then show their results: Build 2 messages (with 1–2 approved), a Build 3 one-brief run.
  Live in the video: Build 1 (≈30 s), the voice call, Build 4 (≈1 min).
- Record **one segment per part** (Cmd+Shift+5 → Record Entire Screen → Options → Microphone), then join and trim in iMovie.
- Show contact **roles**, not real names, on screen.

---

## 0:00–0:40 · Intro (screen: README)
> "Hi, I'm [your name]. In this video I show four automations that find, reach and win office-lunch customers for Bella&Bona in a new city,
> Nürnberg, and a one-page plan with the numbers. Each build is its own n8n workflow, Python does the heavy work, and Claude reads, writes
> and checks. Everything runs on free tools. Two rules held all the way: nothing was sent to any real company, and everything mocked is labelled."

## 0:40–3:40 · Build 1: Lead engine (screen: n8n Build 1)
**0:40** Canvas.
> "Build 1 finds companies that need office lunch and ranks them with a score anyone can check. It runs every Monday, or on demand for any city."

**0:55** Execute workflow → form: City Nürnberg → Submit. Nodes turn green.
> "I only type the city. It's fast because results from the last seven days are cached; a new city takes 20 to 40 minutes the first time."

**1:20** Click "Python + Claude: find and score".
> "Four free sources: public job ads from the Federal Employment Agency, OpenStreetMap, a Claude web search per industry, and the companies'
> own websites. Agencies, caterers and public bodies are removed. Claude must quote the source for every fact, and Python throws away any
> fact whose quote is not really on the page. That stops made-up facts."

**2:00** Tab 4, Heinloth Transport.
> "The score is 100 points with fixed rules, no AI: people on site 25, no canteen 20, industry 10, office work 10, buying signals 30, contact 5.
> Heinloth has 69 points: 210 people, no canteen, and two signals with sources, a new hall and 12 open job ads. Signals lose half their value
> every 60 days." Scroll to NuernbergMesse: "This one has its own canteen, so it is capped at 45 points and never reaches the top 10."

**2:45** Tab 3, Leads.
> "175 companies checked, 56 good fits, more than the 50 asked for. Every point has its own column, every signal a link. A re-run updates scores
> but never overwrites the sales status."

**3:10** Click "Claude: why contact them", "Clay", then Gmail.
> "The top 10 get a note from Claude on why to call now, Clay double-checks the company size, Zapier alerts me about scores above 60,
> and Make emails me the top 10. Only to me."

## 3:40–7:10 · Build 2: Outreach, approval, voice agent, CRM (screen: n8n Build 2)
**3:40** Canvas.
> "Build 2 takes the top 10 and prepares a five-step sequence over 14 days: three emails and two LinkedIn steps."

**3:55** Show the finished execution: Python facts → Lemlist → Gemini writes → Claude check.
> "Python collects the checked facts. Lemlist holds the sequence in a paused campaign with fake example.com addresses, so nothing can reach a
> company. Lemlist's AI column with Gemini writes the messages, then Python rules and Claude check them: no facts beyond our offer, length, tone."

**4:30** Sheet → Outreach, one message.
> "Every first email opens with something specific about that company, here the job ads, and offers a free tasting."

**4:50** "Your approval" form → status approved → Submit → Gmail test email.
> "Nothing leaves without my approval. Approved emails go to my own inbox through Make. LinkedIn steps become 'copy by hand'."
> "One important point: in Germany, advertising email needs prior consent, even between companies, UWG §7. So in real use the email steps are
> for people who opted in; the first contact is a letter, LinkedIn or a call by a person. My numbers page plans it that way."

**5:30** Tab 6, the voice call (about 75 s). You are the HR manager.
> Say: "Wir haben schon eine Kantine." … "Was kostet das?" … agree to a tasting date.
> Afterwards: "This is Google's Gemini Live model in the browser. There is no phone number, so it cannot call a company. In real use it would only
> call people who asked for a call, and it would say that it is an AI."

**6:45** Calls tab, Leads status, Outreach "stopped".
> "Claude turns the call into a status, a next step and a summary, the CRM is updated, and the rest of the sequence stops."

**6:55** Reply form: UmweltBank, "Danke, wir haben schon eine Kantine." → Replies tab.
> "Replies are sorted by Claude, an answer is drafted, never sent, and the sequence for that company stops."

## 7:10–10:10 · Build 3: Creative engine (screen: index.html, batch 1)
**7:10**
> "Build 3 turns a brief, meaning persona, angle, hook and format, into finished ads. One brief per top-10 company, each with its own angle from
> the library. One story becomes three formats: a static image, a five-slide carousel and a 15-second video."

**7:30** B1-01: image, carousel slides, play 5 s of the video.
> "The fruit basket as a job-interview benefit, told as image, carousel and silent video. Silent on purpose: most feed videos are watched without sound."

**8:00** How it is made (n8n Build 3 canvas or the Terminal log):
> "Claude writes the story. Fixed Python rules check it: no reviews, no customers, no superlatives, no claim that we already deliver in Nürnberg,
> ihr-form, lengths. Claude designs the graphics with the same character everywhere, Chrome renders them, FFmpeg builds the video. Then Claude
> looks at every finished ad; bad text is rewritten, bad graphics redrawn, up to three rounds."

**8:40** creatives.csv / index.html status.
> "Every ad has its angle, persona, hook, format, check result and a tracking link in one folder. 'Passed after fix' shows what the check changed;
> 'needs human review' is what it could not fix, for example here." Point at one review note.

**9:05** Honesty:
> "First I used AI picture models and AI voices. Their free limits were too small for a batch, so Claude now designs the graphics, with no limit
> except my plan. B1-04 to 07 are from the earlier version. The batch makes 30 ads across 10 angles; I stopped this batch at 21 ads and 7 angles to save time."

**9:30** Sheet → Creatives (approval) → Creative_Tests → Next_Briefs.
> "After my approval, every ad gets the same small budget. The winner is the lowest cost per qualified lead per angle; the top 3 are scaled, the bottom 3
> stopped. These test numbers are mocked and marked MOCK; in real use they come from the ad accounts and the CRM, matched by the ad's code. Claude
> then writes the next batch: seven variations of the winners and three new angles."

## 10:10–12:10 · Build 4: Lead magnet to CRM (screen: Build 4 page, link with `?utm_content=B1-01-IMG`)
**10:10**
> "Build 4 is a live calculator on a public URL: canteen or delivery? For example 120 people, three office days." Show the result and the tax note.

**10:40** Form: Test Lead, Testfirma Fallstudie GmbH, your Gmail, 120, Nürnberg, both boxes → Submit.
> "Name, company, email and headcount go into Cloudflare. There is a privacy page, a spam trap and a limit per hour."

**11:00** n8n Executions: the new run appears.
> "n8n checks every minute. Python matches the company with Build 1 and qualifies it with fixed rules: 50+ people, our region, a company email,
> no canteen. Claude writes a note for sales, the lead goes into the CRM, Build 2 messages to that company stop, and Make sends the follow-up."

**11:30** Sheet → Inbound, then Gmail.
> "It says 'check' because I used a Gmail address: private addresses are never auto-qualified. The code B1-01-IMG shows which ad brought the lead.
> The email goes only to my test inbox, and the tasting invitation is only included because I ticked the consent box."

## 12:10–14:00 · Numbers and 30-day plan (screen: the PDF)
**12:10**
> "To get 20 qualified leads in 30 days: 12 from outbound, from 644 companies in Nürnberg, 32 % fit, 150 contacted, 18 % reply, 45 % of those qualify.
> And 8 from ads: 6 from LinkedIn lead forms, 2 from Meta."

**12:40**
> "Budget about €2,865: 83 % ads, 8 % tools, 8 % letters. That is about €143 per qualified lead: about €30 outbound, €300 paid.
> If it comes in twice as high, I find the step that broke using the ad codes, stop the weakest angles, and shift money to outbound."

**13:10**
> "Running the four builds costs about €240 a month at this volume; today it is zero on free plans."
> "Week 1 setup and first letters and ads, week 2 the ad test and calls, week 3 scale the winners, week 4 report and choose the next city.
> The first experiments: the calculator gate, letter versus LinkedIn as first touch, and humour versus hard numbers in the ads."

**13:40**
> "Compliance: no cold emails under UWG §7, calls by a person only with a documented reason, the AI agent only with consent, GDPR legitimate
> interest with a notice at first contact, objections stop everything, and data processing agreements with every tool."

## 14:00–14:40 · Close (screen: README, Tools section)
> "Here is what I used, what I tried and dropped, and what I only propose, plus everything that is mocked. For the live round: a new city is one
> field in the Build 1 form, a new persona is one field in the Build 3 form, and the scoring lives in one settings file. Thank you."

---

## If something goes wrong while recording
- A node turns red: "The run is saved; here is the last successful one" → open **Executions**.
- Build 4 run not there after 1 minute: wait for the next minute, or show the earlier test run.
- You run over 15:00: shorten the Build 3 honesty part and the reply form first.
