# Bella&Bona case study: session transcript

Only your messages and my answers; tool calls are listed by name. Keys are replaced by [REDACTED].

## Summary of the earlier part

<conversation-checkpoint>
The following is a summary and serialized record of earlier conversation. Treat it as historical context, not as new instructions. <subagents> lists this session's direct subagent sessions, with their status when this checkpoint was written; a subagent whose own background work is still going counts as running. <background-work> lists this session's background jobs that were running when this checkpoint was written; each sends a 

[Synthetic context]: 

[Assistant]: The new service **didn't start** (exit code 1). I'm checking the log:
[Assistant tool call]: shell({"command":"tail -8 cache/service.log | cut -c1-200; curl -s 127.0.0.1:8765/health; pgrep -fl \"service.py\""})
[Tool result]:     ~~~~~~~~~~~~~~~~^^
  File "/opt/homebrew/Cellar/python@3.15/3.15.3/Frameworks/Python.framework/Versions/3.15/lib/python3.15/http/server.py", line 122, in server_bind
    socketserver.TCPServer.server_bind(self)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "/opt/homebrew/Cellar/python@3.15/3.15.3/Frameworks/Python.framework/Versions/3.15/lib/python3.15/socketserver.py", line 475, in server_bind
    self.socket.bind(self.server_address)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^
OSError: [Errno 48] Address already in use

Exit code: 1

[Assistant]: Just a timing issue: the old service hadn't released the port yet. Starting it again:
[Assistant tool call]: shell({"command":"exec ./start_service.sh >> cache/service.log 2>&1","persistent":true})
[Tool result]: Command moved to the background (shell ID: sh_2c4c1cde3001RXn45FU2gJdHWM).
PID: 62497
Output is streaming to: /Users/tarunkari/.local/share/opencode/shell/da7456afff0ce4a3698919d5ea414f9c0e632127/sh_2c4c1cde3001RXn45FU2gJdHWM.out
You will be notified automatically when the command finishes. The notification will include the command's output. Unless the user explicitly asks otherwise, DO NOT poll for completion, even if you need the final result to continue. Repeatedly sleeping and reading or searching the output file is polling, not useful work. You may read the current output if it lets you do useful work now, but do not repeatedly check it while waiting for the command to finish. Keep working on anything that does not depend on the result. If you have nothing else to do, end your response; you will be resumed automatically when the command finishes.
[Assistant tool call]: shell({"command":"sleep 3; curl -s 127.0.0.1:8765/health; echo; grep -c \"^NVIDIA_API_KEY=nvapi-\" .env"})
[Tool result]: {"ok": true, "busy": false}
0

Exit code: 1

[Assistant]: I've built in the new picture backup and the open-source voice, and the service is running again. Build 3 is published in n8n. Only the NVIDIA key is missing, so that part isn't tested yet.

## What runs where
| Job | 1st choice | Backup | Last backup |
|---|---|---|---|
| **Pictures** | Cloudflare FLUX.2 klein (with reference picture) | **NVIDIA**, same model, **after you add the key** | clear error message |
| **Voice** | Gemini | **Qwen3-TTS** (open source, Hugging Face) | Mac voice |
| **Listening check** | Gemini | — | — |

The columns `pictures_by` and `voice` show which tool made each ad.

## Tested
- **Voice chain:** Gemini (used up) → Qwen3-TTS → Mac voice. It switched correctly. But Qwen is **out of free minutes for today**, because my earlier tests used them up. It works again tomorrow at about **02:45**, and then only for about **3–10 voices a day**, so as a backup.
- **NVIDIA:** I'll test it as soon as your key is in `.env`.

**Listening check:** when Gemini is used up, there's **no check** of the voice. The video then isn't marked as bad, just unchecked. If you want, I can add Gemini Transcribe 1 later. It has its own free daily limit, with no new account.

## Next for you
1. **NVIDIA key:** follow the 5 steps from my last message (build.nvidia.com → Get API Key → the Terminal line). Then write **"nvidia done"**, and I'll test 1 picture.
2. **Build 3 run:** best **after 09:00**, when the Gemini voice is back. If Cloudflare's pictures aren't free yet, NVIDIA draws them.

The service stopped once because the port wasn't free yet; restarting it fixed that.

[User]: remove cloudflare and gemini for build 3 and use nvidia and qwen

[Assistant]: Got it: **pictures only NVIDIA, voice only Qwen3-TTS.** I'm doing it, with three consequences you should know about first:

1. **Pictures without a reference:** NVIDIA's free FLUX.2 klein doesn't take your own reference picture, so the character in pictures 2–4 can vary a bit. Claude's check catches it (redraw or "needs human review").
2. **Voice limit:** Qwen runs on Hugging Face's **5 free GPU minutes a day**. That's probably **about 10 voices a day**, about one batch, maybe less. When it's used up, I'll keep the **Mac voice as the last backup** (it's offline on your Mac, not Gemini), so the batch doesn't stop. Tell me if you'd rather have no backup.
3. **Listening check:** it used Gemini too. I'm switching it to **Whisper** (open source, Hugging Face), which shares the same 5 minutes. If they're used up, the video stays unchecked.

The keys in `.env` stay, because Gemini is also used in **Build 2's voice agent**. Only Build 3 stops using them.
[Assistant tool call]: shell({"command":"grep -n \"generativelanguage\\|IMAGE_MODEL\\|VOICE_MODELS\\|gemini_ready\\|QUOTA\\|spent_today\\|NEURONS\\|cloudflare\\|CLOUDFLARE\" leadengine/creatives.py | cut -c1-150"})
[Tool result]: 37:IMAGE_MODEL, VOICE_MODELS = "@cf/black-forest-labs/flux-2-klein-4b", ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")
253:NEURONS = CACHE / "creative_neurons.json"
256:def spent_today():
258:    data = json.loads(NEURONS.read_text()) if NEURONS.exists() else {}
301:    key = hashlib.sha1(json.dumps([IMAGE_MODEL, prompt, size, seed, hashlib.sha1(reference).hexdigest() if reference else ""]).encode()).hexdigest
310:    url = f"https://api.cloudflare.com/client/v4/accounts/{env('CLOUDFLARE_ACCOUNT_ID')}/ai/run/{IMAGE_MODEL}"
312:        r = requests.post(url, headers={"Authorization": f"Bearer {env('CLOUDFLARE_API_TOKEN')}"}, files=form, timeout=180)
316:            day, data, used = spent_today()
318:            NEURONS.write_text(json.dumps(data))
459:    if not path.exists() and qwen.exists() and not gemini_ready():
461:    elif not path.exists() and backup.exists() and not gemini_ready() and HF_VOICE["empty_until"] > time.time():
466:        part, models, used_up = None, VOICE_MODELS[attempt % 2:] + VOICE_MODELS[:attempt % 2], set()
468:            if model in used_up or QUOTA["empty_until"] > time.time():
470:            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
[truncated]

[Assistant tool call]: read({"path":"leadengine/creatives.py","offset":248,"limit":80})
[Tool result]: Read file leadengine/creatives.py, lines 248-327
248:         draft = story
249:     return story, wrong
250: 
251: 
252: # ---------- 2. Pictures
253: NEURONS = CACHE / "creative_neurons.json"
254: 
255: 
256: def spent_today():
257:     day = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
258:     data = json.loads(NEURONS.read_text()) if NEURONS.exists() else {}
259:     return day, data, data.get(day, 0.0)
260: 
261: 
262: CF_EMPTY = {"until": 0.0}                             # Cloudflare said "limit used up": skip it for an hour
263: NVIDIA_URL = "https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.2-klein-4b"
264: 
265: 
266: def nvidia_draw(prompt, size, seed, path):
267:     """Backup when Cloudflare's free limit is used up: the same FLUX.2 klein 4B model on NVIDIA's free API (build.nvidia.com, for prototyping).
268:     NVIDIA's free endpoint does not take an own reference picture, so the character comes from the detailed description and the seed;
269:     Claude's check catches a character that looks different and has the picture drawn again."""
270:     if not env("NVIDIA_API_KEY"):
271:         raise RuntimeError("Cloudflare's free limit is used up (it counts the last 24 hours) and there is no 
[truncated]
[Assistant tool call]: read({"path":"leadengine/creatives.py","offset":450,"limit":100})
[Tool result]: Read file leadengine/creatives.py, lines 450-549
450: 
451: def speak(text, style, voice, target, attempt=0):
452:     """Gemini TTS, free plan. The style goes in its own field: this model reads everything in "text" aloud.
453:     If the free daily quota is used up, the macOS voice takes over, so a batch never stops because of the voice."""
454:     key = hashlib.sha1(json.dumps(["v3", text, style, voice, attempt]).encode()).hexdigest()
455:     path = CACHE / "creative_voice" / f"{key}.wav"
456:     backup = CACHE / "creative_voice" / f"{key}.mac.wav"
457:     qwen = CACHE / "creative_voice" / f"{key}.qwen.wav"
458:     ENGINE["used"] = f"Gemini {voice}"
459:     if not path.exists() and qwen.exists() and not gemini_ready():
460:         path, ENGINE["used"] = qwen, f"Qwen3-TTS (open source, Hugging Face), {'male' if MAC.get(voice, 'Anna') in MALE else 'female'} (backup)"
461:     elif not path.exists() and backup.exists() and not gemini_ready() and HF_VOICE["empty_until"] > time.time():
462:         path, ENGINE["used"] = backup, f"macOS {MAC.get(voice, 'Anna')} (backup)"
463:     elif not path.exists():
464:         body = {"contents": [{"parts": [{"text": text.replace("\n", " <short pause>\n"), "speech_metadata": {"style": st
[truncated]

[Assistant]: I'm now rewriting both parts of the pipeline:
[Assistant tool call]: shell({"command":".venv/bin/python - <<'EOF'\np='leadengine/creatives.py'; s=open(p).read()\n# ---------- pictures: NVIDIA only\na=s.index('# ---------- 2. Pictures\\n'); b=s.index('def pictures(story, seeds):')\ns=s[:a]+'''# ---------- 2. Pictures\nNVIDIA_URL = \"https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.2-klein-4b\"\n\n\ndef draw(prompt, size, reference=None, seed=7):\n    \"\"\"FLUX.2 klein 4B (open source, Black Forest Labs) on NVIDIA's free API (build.nvidia.com, for prototyping, about 40 pictures a minute).\n    NVIDIA's free endpoint does not take an own reference picture, so the character comes from the detailed description and the seed;\n    Claude's check catches a character that looks different and has the picture drawn again with a new seed.\n    Pictures from earlier runs (drawn on Cloudflare) stay in the cache and are reused; the column pictures_by says so.\"\"\"\n    key = hashlib.sha1(json.dumps([IMAGE_MODEL, prompt, size, seed, hashlib.sha1(reference).hexdigest() if reference else \"\"]).encode()).hexdigest()\n    path = CACHE / \"creative_images\" / f\"{key}.jpg\"\n    if path.exists():\n        return path\n    if not env(\"NVIDIA_API_KEY\"):\n        raise RuntimeError(\"No NVIDIA_API_KEY in .env. Create a free key on build.nvidia.com and add it, then run again.\")\n    prompt = re.sub(r\"^Keep exactly the same character and drawing style as in the reference image\\\\. \", \"\", prompt)\n    for attempt in range(4):\n        r = requests.post(NVIDIA_URL, headers={\"Authorization\": f\"Bearer {env('NVIDIA_API_KEY')}\", \"Accept\": \"application/json\"}, timeout=180,\n                          json={\"prompt\": prompt, \"width\": size[0], \"height\": size[1], \"steps\": 4, \"seed\": seed, \"mode\": \"Image Generation\"})\n        if r.status_code == 200:\n            art = (r.json().get(\"artifacts\") or [{}])[0]\n            if art.get(\"finishReason\") not in (None, \"SUCCESS\") or not art.get(\"base64\"):\n                raise RuntimeError(f\"NVIDIA did not draw the picture ({art.get('finishReason')}), probably its safety filter; try another seed or prompt.\")\n            path.parent.mkdir(parents=True, exist_ok=True)\n            Image.open(io.BytesIO(base64.b64decode(art[\"base64\"]))).convert(\"RGB\").resize(size, Image.LANCZOS).save(path, quality=95)\n            path.with_suffix(\".nvidia\").write_text(\"black-forest-labs/flux.2-klein-4b\")   # marker: drawn by NVIDIA\n            return path\n        if r.status_code in (401, 403):\n            raise RuntimeError(f\"NVIDIA refused the key ({r.status_code}). Check NVIDIA_API_KEY in .env.\")\n        if r.status_code == 402 or \"credit\" in r.text.lower():\n            raise RuntimeError(\"NVIDIA's free credits are used up. Finished pictures are saved, so just run again later.\")\n        time.sleep(10 * (attempt + 1))                  # 429 (about 40 a minute) or busy: wait and try again\n    raise RuntimeError(f\"NVIDIA answered {r.status_code}: {r.text[:200]}\")\n\n\ndef drawn_by(paths):\n    return \", \".join(sorted({\"NVIDIA (FLUX.2 klein 4B)\" if Path(p).with_suffix(\".nvidia\").exists() else \"Cloudflare (FLUX.2 klein 4B, earlier run)\" for p in paths}))\n\n\n'''+s[b:]\ns=s.replace('IMAGE_MODEL, VOICE_MODELS = \"@cf/black-forest-labs/flux-2-klein-4b\", (\"gemini-3.8-flash-tts\", \"gemini-3.8-flash-lite-tts\")',\n            'IMAGE_MODEL = \"@cf/black-forest-labs/flux-2-klein-4b\"   # kept in the cache key, so pictures from earlier runs are reused')\n\n# ---------- voice: Qwen3-TTS, macOS as the last backup\na=s.index('def speak(text, style, voice, target, attempt=0):'); b=s.index('ONES = \"null eins')\ns=s[:a]+'''def speak(text, style, voice, target, attempt=0):\n    \"\"\"Qwen3-TTS (open source) speaks the German voice. If Hugging Face's free GPU time is used up,\n    the macOS voice takes over, so a batch never stops because of the voice.\"\"\"\n    key = hashlib.sha1(json.dumps([\"v3\", text, style, voice, attempt]).encode()).hexdigest()\n    qwen = CACHE / \"creative_voice\" / f\"{key}.qwen.wav\"\n    backup = CACHE / \"creative_voice\" / f\"{key}.mac.wav\"\n    who = \"male\" if MAC.get(voice, \"Anna\") in MALE else \"female\"\n    if qwen.exists():\n        path, ENGINE[\"used\"] = qwen, f\"Qwen3-TTS (open source), {who}\"\n    elif backup.exists() and HF_VOICE[\"empty_until\"] > time.time():\n        path, ENGINE[\"used\"] = backup, f\"macOS {MAC.get(voice, 'Anna')} (backup)\"\n    else:\n        used = qwen_voice(text, style, voice, qwen)\n        if used:\n            path, ENGINE[\"used\"] = qwen, used\n        else:\n            path, ENGINE[\"used\"] = backup, mac_voice(text, voice, backup)\n    ff(\"-i\", path, \"-af\", \"silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_duration=0.32:stop_threshold=-40dB,\" + tempo(path) + \"loudnorm=I=-16:TP=-1.5,adelay=250:all=1\", \"-ar\", 48000, target)\n    return target\n\n\n'''+s[b:]\ns=s.replace('''    \"\"\"Backup when Gemini's free voice is used up: Qwen3-TTS 'voice design' (a description of the voice, like Gemini's style field).''','''    \"\"\"Qwen3-TTS 'voice design' (Apache 2.0): the voice is described in words (the brief's voice style).''')\ns=s.replace('    return f\"Qwen3-TTS (open source, Hugging Face), {who} (backup)\"','    return f\"Qwen3-TTS (open source), {who}\"')\ns=s.replace('''    \"\"\"Backup when the free Gemini voice is used up for the day: the built-in German voices of macOS (free, offline).\"\"\"''','''    \"\"\"Last backup when Hugging Face's free GPU time is used up: the built-in German voices of macOS (free, offline).\"\"\"''')\n\n# ---------- listening check: Whisper (open source) on Hugging Face\na=s.index('def heard(sound, script):'); b=s.index('def tempo(path):')\ns=s[:a]+'''STT_SPACE = \"hf-audio/whisper-large-v3\"               # Whisper large-v3 (MIT), Hugging Face audio team's Space\n\n\ndef heard(sound, script):\n    \"\"\"Quality check for the voice: Whisper writes down what it hears, Python compares it with the script (1.0 = identical).\n    Returns (None, \"\") if Hugging Face's free GPU time is used up; the video then stays unchecked, not failed.\"\"\"\n    words = lambda t: re.sub(r\"\\\\d+\", lambda m: f\" {german_number(int(m[0]))} \", re.sub(r\"(\\\\d)\\\\.(\\\\d{3})\", r\"\\\\1\\\\2\", re.sub(r\"[^a-zäöüß0-9. ]\", \" \", t.lower().replace(\"&\", \" und \")))).replace(\".\", \" \").split()\n    if HF_VOICE[\"empty_until\"] > time.time():\n        return None, \"\"\n    for attempt in range(2):\n        try:\n            from gradio_client import Client, handle_file\n            HF_VOICE[\"stt\"] = HF_VOICE.get(\"stt\") or Client(STT_SPACE, token=env(\"HF_TOKEN\") or None, verbose=False)\n            text = HF_VOICE[\"stt\"].predict(inputs=handle_file(str(sound)), task=\"transcribe\", api_name=\"/transcribe\")\n            return round(difflib.SequenceMatcher(None, words(script), words(text)).ratio(), 2), text\n        except Exception as e:\n            HF_VOICE[\"stt\"] = None\n            if \"quota\" in str(e).lower() or \"exceeded\" in str(e).lower():\n                HF_VOICE[\"empty_until\"] = time.time() + 3600\n                break\n            time.sleep(8)\n    log(\"   listening check skipped: Whisper on Hugging Face not available\")\n    return None, \"\"\n\n\n'''+s[b:]\nopen(p,'w').write(s)\nleft=[w for w in (\"generativelanguage\",\"GEMINI_API_KEY\",\"VOICE_MODELS\",\"gemini_ready\",\"QUOTA[\",\"cloudflare.com\",\"CLOUDFLARE_\",\"NEURONS\",\"CF_EMPTY\") if w in s]\nprint(\"left over:\", left)\nEOF\n.venv/bin/python -c \"import leadengine.creatives as C; print('imports ok')\"; grep -n \"Gemini\\|Cloudflare\" leadengine/creatives.py | cut -c1-140"})
[Tool result]: left over: []
imports ok
4:Claude writes, FLUX on Cloudflare draws (free plan), Gemini speaks (free plan), Chrome and FFmpeg put it together,
260:    Pictures from earlier runs (drawn on Cloudflare) stay in the cache and are reused; the column pictures_by says so."""
288:    return ", ".join(sorted({"NVIDIA (FLUX.2 klein 4B)" if Path(p).with_suffix(".nvidia").exists() else "Cloudflare (FLUX.2 klein 4B, ea


[Assistant]: No Cloudflare or Gemini calls are left in Build 3. I'm fixing the description at the top of the file and the n8n note:
[Assistant tool call]: shell({"command":"sed -n 1,6p leadengine/creatives.py; grep -n \"Gemini\\|Cloudflare\" service.py cache/make_b3.py | cut -c1-200"})
[Tool result]: """Build 3: the creative engine. A brief (persona, angle, hook, format) goes in, finished ads come out.

One brief = one small campaign: the same story as a static image, a 5-slide carousel and a 15-second video.
Claude writes, FLUX on Cloudflare draws (free plan), Gemini speaks (free plan), Chrome and FFmpeg put it together,
then fixed rules and Claude check it. Everything stays on this Mac; nothing is uploaded to an ad account.
"""
service.py:18:Build 4, inbound leads from the public calculator (the Cloudflare key stays in .env, not in n8n):
service.py:19:POST /inbound/pending  {}                                  new leads waiting in Cloudflare D1
service.py:22:POST /inbound/ack      {"ids": [...]}                      tells Cloudflare the leads are in the CRM
cache/make_b3.py:114:     "**Cloudflare FLUX.2 klein** (free) draws 4 pictures with the same character, **Gemini** (free) speaks the German voice, **Chrome + FFmpeg** build image, carousel (PNG + PDF)
cache/make_b3.py:116:     "**Quality check:** Claude looks at the finished ads, Gemini listens to the voice. Bad pictures are drawn again, bad text rewritten, then checked once more. About 3 to 5 minu


[Assistant tool call]: shell({"command":".venv/bin/python - <<'EOF'\np='leadengine/creatives.py'; s=open(p).read()\ns=s.replace(\"Claude writes, FLUX on Cloudflare draws (free plan), Gemini speaks (free plan), Chrome and FFmpeg put it together,\",\n \"Claude writes, FLUX.2 klein on NVIDIA's free API draws, Qwen3-TTS speaks (open source, free GPU time on Hugging Face),\\nChrome and FFmpeg put it together,\")\nopen(p,'w').write(s)\np='cache/make_b3.py'; s=open(p).read()\nlines=s.split(\"\\n\")\nfor i,l in enumerate(lines):\n    if \"**Cloudflare FLUX.2 klein** (free) draws 4 pictures\" in l:\n        lines[i]='''     \"**NVIDIA FLUX.2 klein 4B** (open-source model, free API) draws 4 pictures of the same character, **Qwen3-TTS** (open source, free GPU time on Hugging Face) speaks the German voice, **Chrome + FFmpeg** build image, carouse

_tools: shell_

_tools: read_

_tools: read_

_tools: shell_

_tools: shell_

_tools: write_

_tools: read_

_tools: shell_

### Claude (2026-12-30 02:49)

Rendered in 1:40 min. Before the scoring, I'm looking at the results myself:

_tools: read_

### Claude (2026-12-30 02:49)

This is clearly better than the SVG test from before. One weak spot: the banana looks more like a bagel. Now the carousel and video:

_tools: read_

_tools: read_

_tools: shell_

### Claude (2026-12-30 02:49)

The motion works through the whole 15 s, and the scene changes are clear cuts. A quick look at three moments in the middle of an animation:

_tools: shell_

_tools: read_

_tools: shell_

_tools: read_

### Claude (2026-12-30 02:50)

The banana is now clearly a banana, in every slide and in the video. Now the honest comparison: Claude scores **the old FLUX version (A)** and **the new version (B)**, with the same texts:

_tools: shell_

_tools: question_

### Claude (2026-12-30 02:52)

Building it in. First I'm reading the parts of the pipeline that change (story, pictures, render, check):

_tools: read_

_tools: read_

### Claude (2026-12-30 02:53)

Before I change anything, I'm checking what else uses the voice and picture functions (Build 2 also has a voice agent):

_tools: shell_

_tools: read_

_tools: shell_

_tools: write_

### Claude (2026-12-30 02:55)

Now I'm putting the block in and adapting the story, rules and `make()`:

_tools: shell_

### Claude (2026-12-30 02:55)

Removing the leftover voice field from the briefs too, then a check for leftover or missing names:

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

_tools: execute_

_tools: shell_

### Claude (2026-12-30 03:00)

The B1-01 test is still running, so I don't have its result yet. Rough timing:

- **This test** (1 brief, 3 ads): about **4–7 minutes**, plus about 3 minutes if the check sends something back for a fix.
- **Full batch** (10 briefs, 30 ads): about **40–70 minutes**. It runs by itself once started.

**Build 3 no longer uses a picture model or a voice.** Claude writes the ads and designs the graphics, and Chrome and FFmpeg build the image, the carousel and the silent 15-second video. The only limit left is your Claude plan. That means NVIDIA, Qwen and Whisper are out again, and I've uninstalled the Hugging Face software again. I also updated the Build 3 note in n8n, republished the workflow, and restarted the local service. The old version of the code is saved as `cache/creatives_before_claude_design.py`.

When the test finishes, I'll check the three ads, tell you the result, and then start the full batch.

## You (2026-12-30 03:02)

shall i click on execute in build 3 in n8n

_tools: shell_

_tools: shell_

### Claude (2026-12-30 03:02)

**Not yet, please wait.** My B1-01 test is still running (about 6½ minutes so far). The first version of all 3 ads is done, and Claude's quality check is now looking at them, maybe with a fix round.

If you start Build 3 now, two runs would work at the same time. The batch would also make B1-01 again, and both would write into the same files.

**What happens next:**
1. When the test finishes, I'll look at the 3 ads and tell you whether they're good.
2. I'll check that n8n can still write to your Google Sheet, so the batch doesn't fail at the end after an hour of work.
3. Then I'll give you the exact steps. Build 3 doesn't start with the **Execute** button but with its form: **localhost:5678/form/bb-creatives** → city **Nürnberg** → "30 creatives" → batch **1**. After that it runs on its own for about 40–70 minutes.

I'll let you know as soon as the test is done.

### Claude (2026-12-30 03:04)

The test is done (8 minutes). Before I explain the result, I'm looking at the 3 ads myself:

_tools: read_

_tools: read_

_tools: read_

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2026-12-30 03:04)

**Yes, you can start Build 3 now.** The fix is in, the service is running again, and n8n wrote to your Google Sheet successfully at 02:25 today (the Build 4 test), so the save step at the end should work.

## Test result (B1-01, 8 minutes)
| Ad | Result |
|---|---|
| Image | **passed** |
| Carousel | **passed after fix**: the check found a joke in slide 2 that didn't work, and Claude rewrote it |
| Video | **needs human review**: the empty chair seemed to be asking the question |

I've fixed the cause of the video problem. The design may now show a **simple figure without a face** when the story needs one, like the applicant. B1-01 is made again in the batch anyway.

## Steps
1. Open **http://localhost:5678/form/bb-creatives** in your browser. That's the Build 3 form; the **Execute** button isn't needed.
2. **City:** Nürnberg
3. **What to make:** "30 creatives: Top 10 companies x 3 formats"
4. **Batch number:** 1
5. Leave everything else empty and click **Submit**.

## What to expect
- **About 50–80 minutes.** It's a bit longer than my first estimate, because the check can send an ad back for up to 3 rounds (like B1-01). It runs by itself.
- It **overwrites batch 1**, so all 30 ads end up in the new style.
- **If your Claude plan's limit is reached** midway, finished ads are kept, and a second run continues where it stopped.
- At the end, n8n writes the rows into the **Creatives** tab and sends the "ready for approval" alert.

Write **"started"** once you've clicked Submit. When it's done, I'll check the result: the folder, how many passed, and anything that needs your review.

## You (2026-12-30 03:10)

started

_tools: shell_

### Claude (2026-12-30 03:11)

The service log shows a different run than expected: a **single brief "hr manager checking lunch time" (image only)**, and no batch. I'm checking when it ran and whether your new start reached n8n:

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2026-12-30 03:11)

I found what happened: **the form ran "One brief", not the 30-creatives batch.** Your entries were:

- What to make: **"One brief (fill in the fields below)"**
- Persona: "hr manager", Angle: "hr manager checking lunch time", Format: **Image**

**That run worked.** It made 1 image ad, which **passed after a fix** in 3 minutes (the check had the drawing improved once). It's in `output/creatives/nuernberg_batch_custom/`. This also proves the one-brief path works with the new design.

**The 30-ad batch hasn't started yet.** Please submit again:

1. Open **http://localhost:5678/form/bb-creatives**. Your last run used the editor's test form, which works best only while that n8n tab stays open. This link is the live form, so for a run of about an hour it's the safer choice.
2. **City:** Nürnberg
3. **What to make:** **"30 creatives: Top 10 companies x 3 formats"**. This field decides what runs.
4. **Batch number:** 1
5. Leave **Persona, Angle, Hook and Format empty**, then click **Submit**.

Write **"started"** again, and this time I'll check that the batch began with B1-01.

## You (2026-12-30 09:14)

started

_tools: shell_

_tools: shell_

### Claude (2026-12-30 09:15)

The batch is running, and this time it's the full one: n8n first made the 10 briefs, and it's now working on **B1-01** (the fruit basket, all 3 formats).

- **Duration:** about **50–80 minutes** for 10 briefs and 30 ads. It should be done around **11:05–11:35**.
- **Keep your Mac awake** and the lid open. n8n shows this run as started from the editor's test form again, so **leave the n8n tab open** to be safe.
- **You don't need to do anything.** I'll be notified automatically when the batch is done or stops with an error, and I'll check:
  - all 30 files in `output/creatives/nuernberg_batch_1/`
  - how many passed, were fixed, or need your review
  - that the rows reached the **Creatives** tab in your Google Sheet and the alert was sent
- If the **Claude plan limit** is reached midway, finished ads stay saved, and a second run continues from there.

After that, the next steps are your approval of the creatives, then the numbers page.

## You (2026-12-30 09:22)

hiw much time to finish

_tools: shell_

### Claude (2026-12-30 09:22)

It's 10:22, so the batch has been running for **8 minutes** and is still on the **1st of 10 briefs** (B1-01).

The first check found 2 text problems and 9 design problems, so B1-01 is in its fix round now. It will probably take about **10 minutes** in total, which is slower than average.

**Estimated finish: about 11:10–11:40**, so **roughly 50–80 minutes from now**. It depends mostly on how many ads the check sends back for fixes: a brief without fixes takes about 4 minutes, one with 3 rounds about 9.

I'll get a message automatically when it's done and tell you the result. You can leave it running.

## You (2026-12-30 09:49)

meanwhile how do i run build 4

### Claude (2026-12-30 09:49)

**Build 4 is already running.** It's live on the internet, and n8n checks for new entries every minute. You don't need to start anything in n8n: to run it, you fill in the page like a real visitor would. It doesn't get in the way of the Build 3 batch.

## Steps
1. Open **https://kantine-oder-lieferung.bb-fallstudie.workers.dev**
2. Fill in the calculator, for example 120 people in Nürnberg, and look at the result.
3. In the form below it, enter:
   - **Name:** Test Lead 2
   - **Company:** Testfirma Fallstudie GmbH. Please always use a made-up company, never a real one.
   - **Email:** your Gmail
   - **Headcount:** e.g. 120
   - Tick the consent boxes and click **Submit**.
4. Wait **about 1–2 minutes**, then check three places:
   - **Gmail:** the follow-up email "Eure Auswertung: Kantine oder Lieferung? (Testfirma Fallstudie GmbH)".
   - **Google Sheet:** a new row in the **Inbound** tab (qualification, Claude's sales note, email status) and in the **Leads** tab.
   - **n8n:** the workflow "Build 4 - Inbound…" → **Executions**. The newest run should be all green.

## Good to know
- **The email only goes to your Gmail.** Whatever address you type, it's sent to your own inbox, with "[TEST]" and the planned recipient shown. No company gets anything.
- **With a Gmail address, the qualification shows "check", not "qualified".** That's on purpose: private email addresses are checked by a person. Everything else in the flow is the same.
- **At most 5 entries per hour** from your connection (spam protection). If it blocks you, wait an hour.
- **For the demo video,** this is the "test submission" the case study asks for. It's good to record exactly these steps.

Could you also tell me whether the email from the first test arrived in Gmail? That's still unconfirmed.

## You (2026-12-30 10:08)

stop everything thats enough generating creating engine

### Claude (2026-12-30 10:08)

Stopping now: first the n8n run, then the Python job that is still working in the background:

_tools: execute_

_tools: shell_

### Claude (2026-12-30 10:09)

No automatic retry, so it's safe. Restarting the service:

_tools: shell_

### Claude (2026-12-30 10:09)

The n8n run is stopped (execution 169 shows "error" because I broke it off on purpose). Starting the service again **only for Build 4** (the lead page needs it), then checking what's in the folder:

_tools: shell_

_tools: shell_

### Claude (2026-12-30 10:09)

Everything is stopped. The creative engine isn't making anything anymore, and I've closed the watcher too. The Python service is running again **only so Build 4 (the lead page) keeps working**. It doesn't generate any creatives by itself.

## What the stopped run made
| Brief | State |
|---|---|
| **B1-01, B1-02, B1-03** | **new Claude design**, 9 ads, all passed (most after a fix) |
| **B1-04** | interrupted mid-way: its files are a first new draft (not checked), but its record still describes the old version |
| **B1-05 – B1-07** | still the **old version** from yesterday (FLUX pictures + voice), 9 ads |
| **B1-08 – B1-10** | never made |

So the folder has **18 finished ads across 6 angles**, in two different styles, plus the unchecked B1-04 draft. The Google Sheet, `creatives.csv` and `index.html` **weren't updated by this run**, because that only happens at the end of a batch.

## For your submission
The case study asks for 30 ads across ≥10 angles. You now have fewer, so we should **say that openly**, for example: "pipeline shown with 3 briefs in the final design (9 ads); the batch was stopped on purpose to save time and the Claude plan; the remaining briefs run the same way."

I won't generate anything more. If you want, I can **tidy the folder without generating anything**: label B1-04 "interrupted, not checked" and rebuild `index.html` and `creatives.csv` from what exists. Shall I do that, or go straight to the **numbers page**?

## You (2026-12-30 10:11)

lets execute  build 1 completely for my practice

_tools: shell_

_tools: shell_

_tools: shell_

## You (2026-12-30 10:11)

[Request interrupted by user]

## You (2026-12-30 10:12)

lets execute  build 1 completely for my practice and tell me what to do and how to do and where to see everything

### Claude (2026-12-30 10:12)

I'm checking a few details first, so the steps I give you are exact: what the run does, what it writes, and where:

_tools: shell_

### Claude (2026-12-30 10:12)

Build 1 is ready to practise, and the service is running. Do it in this order:

## 1. Start it
1. Open **http://localhost:5678/workflow/bbLeadEngine0001** ("Build 1 - Lead engine").
2. Click **Execute workflow**, the button at the bottom of the canvas. If n8n asks which trigger to use, choose **City form**.
3. A form called **"Lead engine"** opens in a new tab. Fill it in:
   - **City:** Nürnberg
   - **Radius km:** leave empty (it uses 25)
   - **Companies to check:** leave empty (it uses 215)
4. Click **Submit**, then go back to the n8n tab.

**Duration:** about **20–60 seconds**. It's fast because results from the last 7 days are saved and reused.

## 2. Watch it run in n8n
The nodes turn **green** from left to right, and each shows how many items passed through it:
1. **Run settings:** city, radius and number of companies.
2. **Python + Claude: find and score:** finds the companies, checks signals (job ads, growth, canteen yes/no) and gives each a **score**.
3. **Google Sheets: save all leads:** writes all companies to the sheet.
4. **High score only → Zapier:** only top-scoring companies go into the **Alerts** tab.
5. **Top 10 → Claude: why contact them → Clay: check company size:** a note for each of the 10 best.
6. **Google Sheets: add the notes**, then **Make: email me the top 10**.

**Tip:** click any green node and you'll see exactly what came out on the right, for example the score and the reasons per company in "find and score".

## 3. Where to see the results
| Where | What |
|---|---|
| **n8n → Executions** tab (top) | the whole run, step by step, also afterwards |
| **Google Sheet → Leads** tab | all companies with score, fit, signals; the top 10 also get the note |
| **Google Sheet → Alerts** tab | the high-score companies |
| **Gmail** | the Make email with the top 10, **only to your own inbox** |
| Folder **`output/`** | `leads_nuernberg.csv`, `top50_nuernberg.csv`, `top10_nuernberg.md` |

## 4. Practise the live round (optional)
In the live round they'll change one thing, for example the **city**. To practise, run it again with **City: Leipzig**. Leipzig has run before, so it's fast too.

A completely **new city** takes much longer, maybe **20–40 minutes**, and uses a lot of your Claude plan. So only try one if you have the time.

Write **"done"** when it's finished, and I'll check the run and the results with you.

## You (2026-12-30 10:15)

along with that in build 1 show me every tool how it works dont leave anything and also make every link public so when i put it in github company people should access it

### Claude (2026-12-30 10:15)

I'll do both. First I'm reading the whole Build 1 code, so I can explain every tool exactly, without guessing:

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2026-12-30 10:16)

I've read all of Build 1. Here's every tool in the order it runs, then the plan for public links.

# Part 1: Build 1, every tool and how it works

### Start
| # | Tool | What it does | Where to see it |
|---|---|---|---|
| 1 | **n8n** (on your Mac) | The conductor: starts everything in order. Two ways to start: the **City form** (by hand) or **"Every Monday 7am"** (automatic every week). | n8n canvas, **Executions** tab |
| 2 | **Run settings** (n8n node) | Takes city, radius and number of companies from the form. If empty: Nuremberg, 25 km, 215. | click the node → output on the right |
| 3 | **Local Python service** (`service.py`, port 8765) | The bridge between n8n and the Python code. Only reachable from your Mac. API keys stay in `.env`, never in n8n. | `cache/service.log` |
| 4 | **`config.yaml`** | Every setting in one file: city, search words, excluded companies, points for scoring. In the live round you change things **here, not in the code**. | the file itself |

### Step 1–2: find companies ("Python + Claude: find and score")
| # | Tool | What it does |
|---|---|---|
| 5 | **OpenStreetMap Nominatim** (free) | Turns the city name into coordinates. |
| 6 | **Federal Employment Agency job board** (public, free) | Searches job ads in 5 word groups: office/HR jobs, meal allowance, canteen, office move, target industries. Each employer's ads become **signals** (for example "is hiring an office manager"). |
| 7 | **Claude Sonnet + web search** | Searches the web in 10 industries for employers of the right size. Each one needs a **quote and source link**. |
| 8 | **OpenStreetMap Overpass** (free) | All named offices around the city. Adds addresses and confirms that a site exists locally. |
| 9 | **RapidFuzz** (Python) | Merges duplicates ("Datev eG" = "DATEV"). |
| 10 | **Exclusion list** (in `config.yaml`) | Removes companies that are never customers: staffing agencies, caterers, public offices, hospitals, schools, supermarkets. |
| 11 | **`corrections.yaml`** | Facts a person has checked by hand always beat what the engine found. |

### Step 3: read the websites
| # | Tool | What it does |
|---|---|---|
| 12 | **Website reader** (requests + BeautifulSoup) | Finds the website and reads the homepage, legal notice, careers and about pages. It respects `robots.txt` and only reads public pages. |
| 13 | **Chrome (Playwright)** | Backup only: if a page comes back almost empty, it opens it in a real browser. |
| 14 | **Deep read** | Follows the links most likely to mention a **canteen** or the **local site**. |

### Step 4: pull facts out (protected against made-up facts)
| # | Tool | What it does |
|---|---|---|
| 15 | **Claude Haiku: extract** | Reads the pages and pulls out facts: local headcount, canteen yes/no, industry, office or remote, contact, signals. **Every fact needs a quote.** |
| 16 | **Python quote check** | **Rejects every fact whose quote isn't really in the source.** This is the protection against made-up facts. |
| 17 | **Claude Haiku + web search: research** | Fills gaps only, such as no website or unknown size. A result counts only if the page opens and contains the quote. |
| 18 | **Second check (best 90)** | Searches again for a **canteen** (an expensive mistake if missed), then for local headcount, address and contact. |

### Step 5: score it (no AI)
| # | Tool | What it does |
|---|---|---|
| 19 | **Scoring formula** (`score.py`) | Fixed points out of 100, so the same facts always give the same score. **Headcount** 25 (from 50 people; below that, excluded), **no canteen** 20, **industry** 10, **office work** 10, **signals** 30 (a signal loses half its value every 60 days), plus points for a fitting **contact**. A company with a confirmed canteen is **capped at 45 points**, so it never reaches the top 10. Every point is shown in its own column (`pts_headcount`, `pts_canteen`…). |
| 20 | **Cache** (`cache/`) | Saves answers for 7–60 days. That's why your run takes seconds instead of half an hour. |
| 21 | **Files** | `output/leads_nuernberg.csv` (all companies, with points and sources), `leads_nuernberg.json`, `top10_nuernberg.md` |

### After the engine (back in n8n)
| # | Tool | What it does | Where to see it |
|---|---|---|---|
| 22 | **Google Sheets: save all leads** | Writes every company that fits into the **Leads** tab. It updates by `lead_id` and never overwrites the sales team's **status**. | Sheet → Leads |
| 23 | **High score only → Zapier** | Companies above the alert score go into the **Alerts** tab. **Zapier** sees the new row and sends you an email. | Sheet → Alerts, Gmail |
| 24 | **Top 10** (code node) | Takes the 10 best: "yes" first, then "likely". | node output |
| 25 | **Claude: why contact them** | 1–2 sentences per company on why to call now and what to open with, using only checked facts. | node output, Leads → notes |
| 26 | **Clay** (API, free plan) | Second opinion on company size: "agrees" or "check: Clay says…". | node output, Leads |
| 27 | **Google Sheets: add the notes** | Writes the Claude and Clay notes next to the top 10. | Sheet → Leads |
| 28 | **Make** | Emails you the top 10, **only to your own Gmail**. | Gmail |

**Practice tip for the video:** run it, then click nodes 5 → 19 → 22 → 25 → 26 → 28 one after the other, and show one company in the CSV with its points and source links.

# Part 2: "Make every link public"
Some of this works, some of it shouldn't be public:

| Item | Can it be public? | My suggestion |
|---|---|---|
| **Build 4 page** | already public | nothing to do |
| **n8n workflows** | **No**, n8n runs on your Mac (localhost) | GitHub gets the **exported workflow files** (`n8n/*.json`). Anyone can import them into n8n. Your video shows them running. |
| **Google Sheet** | possible, but **risky** | It holds **names of real contact people**, your Gmail and test leads. A public link would publish personal data (GDPR). Better: a **public copy without the contact names**. |
| **Make / Zapier** | as files | Export the blueprints and screenshots into the repo. Before that, I remove your Gmail and webhook URLs. |
| **GitHub repo** | yes, after cleaning | Leave out `.env` (keys), `cache/`, your **voice recordings** in `output/calls/`, and any personal data. I scan everything for keys and emails before anything goes online. |

I won't publish anything or change any sharing setting without your OK. Here's the one decision I need from you:

_tools: question_

_tools: question_

_tools: shell_

_tools: shell_

### Claude (2026-12-30 10:18)

Now the important scan: keys, webhook addresses and your email in every file that would go online:

_tools: shell_

### Claude (2026-12-30 10:18)

No matches at all, which is suspicious. I'm checking that the scan actually looked at anything:

_tools: shell_

_tools: shell_

### Claude (2026-12-30 10:18)

The scan is clean: **no key and no Gmail address** in any of the 75 text files. One more check on the Excel file, then the `.gitignore`:

_tools: shell_

### Claude (2026-12-30 10:18)

Clean as well. Now I'm completing the `.gitignore` (recordings, keys, caches, large tool folders) and collecting the links for the README:

_tools: shell_

_tools: shell_

### Claude (2026-12-30 10:19)

I have everything I need. Writing the `.gitignore` and the `README.md`, the start page that reviewers will see on GitHub:

_tools: write_

_tools: shell_

_tools: shell_

_tools: write_

### Claude (2026-12-30 10:19)

Checking that every link in the README points to a real file, and what exactly would go online:

_tools: shell_

### Claude (2026-12-30 10:20)

The GitHub folder is ready. **154 files, 65 MB**, and every README link points to a real file. I scanned all text files: **no key, no webhook address, no Gmail, and no recordings**. Your keys, `cache/` and your voice recordings stay out through `.gitignore`. I set up Git in the folder, but **nothing is committed or uploaded yet**.

## What you do (I can't do these from here)

### 1. Make the Google Sheet public (2 minutes)
1. Open the sheet → **Share** (top right).
2. Under **General access**, choose **"Anyone with the link"** → **Viewer**.
3. **Copy link** → Done.

The **Inbound** tab contains your Gmail from the Build 4 test. Delete that cell first if you don't want it visible.

### 2. Put it on GitHub (5 minutes)
1. On **github.com**, click **New repository**, name it e.g. `bella-bona-case-study`, set it to **Public**, **don't** tick "Add a README", and click **Create**.
2. In Terminal, run these one after the other. Use your own GitHub username, your name, and the email from your GitHub account.
   ```
   cd "/Users/tarunkari/Projects/Projects_Opencode/Bella&bona_casestudy"
   git config user.name "Your Name"
   git config user.email "your-github-email"
   git add -A
   git commit -m "Bella&Bona case study: Builds 1-4"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/bella-bona-case-study.git
   git push -u origin main
   ```
   On the first push, GitHub asks you to log in.

   Use Terminal rather than GitHub's upload page, which only takes 100 files at a time.

### 3. Links that can't be public
- **n8n runs on your Mac**, so there's no public n8n link. That's normal: reviewers get the **workflow files** in `n8n/` (they can import them) and see them running in your **video**.
- **Demo video:** upload it to YouTube as **"Unlisted"** (or Loom or Google Drive with "anyone with the link") and paste the link into the README's first table.

The README is the start page reviewers see. It has all the links, what each build does with every tool, what is mocked, the tools used vs. tried vs. only proposed, and how to run it. Two places still say "_add link_": the **video** and the **numbers page**, which we still have to make.

How did your Build 1 practice run go? Write **"done"** if it finished, and I'll check it with you.

## You (2026-12-30 10:29)

what should i do in demo video for build 1

### Claude (2026-12-30 10:29)

I'm picking good example companies from your real results for the video, so you know exactly what to show:

_tools: shell_

### Claude (2026-12-30 10:29)

Here's a ready plan for **Build 1, about 3 minutes** of your 15. I've picked real examples from your results.

## Before you record (checklist)
- The service and n8n are running. Open these **4 tabs in this order**:
  1. n8n: **Build 1 - Lead engine** (the canvas)
  2. Google Sheet, **Leads** tab
  3. `output/top10_nuernberg.md` (or the CSV in Excel/Numbers)
  4. Gmail, with the **Make email "top 10"** already open
- **Do one practice run** first, so the cache is warm and the live run takes seconds.
- Zoom the browser to 110–125%, so the text is readable in the video.

## The script (what to show, what to say)

**1. Goal: 15 seconds** (n8n canvas)
> "Build 1 finds companies in a city that need office lunch and ranks them with a score anyone can check. It runs every Monday automatically, or on demand for any city."

**2. Start it live: 30 seconds**
- Click **Execute workflow** → form → **City: Nürnberg** → **Submit**.
> "I only type the city. Radius and the number of companies come from the settings."
- While the nodes turn green:
> "It runs fast because results from the last 7 days are cached. A completely new city takes about 20 to 40 minutes the first time."

Say that cache sentence out loud. It's honest, and it explains the speed.

**3. Where the companies come from: 30 seconds** (click **"Python + Claude: find and score"** → output)
> "Four free sources: public job ads from the Federal Employment Agency, OpenStreetMap, a Claude web search per industry, and the companies' own websites. Agencies, caterers and public bodies are removed automatically."
> "Important: Claude has to quote the source for every fact, and Python throws away any fact whose quote isn't really on the page. That stops made-up facts."

**4. The score, explained with one company: 45 seconds** (open `top10_nuernberg.md` or the CSV)
- Show **#2 Heinloth Transport, 69.3 points**:
> "100 points, fixed rules, no AI. Headcount 25: 210 people on site. No canteen 20. Industry 3, because logistics isn't a core industry. Office work 5. Signals 11.3. Contact 5: an HR contact."
> "It has **two buying signals, each with a source**: a new hall at the Roth site, and 12 open job ads. Signals lose half their value every 60 days, so old news counts less."
- Then show **NuernbergMesse, 45 points, "no: canteen"**:
> "This one has its own canteen, so its score is capped at 45 and it can never reach the top 10."

**5. Into the CRM: 30 seconds** (Sheet → **Leads**)
> "175 companies checked: 49 clear fits and 7 likely, so 56 good leads, more than the 50 asked for. Every point is in its own column, every signal has a link. A re-run updates the scores but never overwrites the sales status."

**6. The top 10 and the alerts: 30 seconds** (click **"Claude: why contact them"**, then **"Clay"**, then Gmail)
> "The best 10 get a note from Claude on why to call now, and Clay double-checks the company size. Top scores go into the Alerts tab, where Zapier notifies me, and Make emails me the top 10. Only to me: nothing goes to any company."

**7. Another city: 15 seconds** (optional, but strong for the live round)
- Form → **City: Leipzig** → Submit, or show `output/leads_leipzig.csv`:
> "For another city, I change only the city. Search words and points are all in one settings file, no code changes."

## Tips
- **Don't read every column.** One company explained well (Heinloth) beats ten shown quickly.
- **If something fails live,** say "the run is saved, here's the last successful one" and open **Executions**.
- Avoid stopping on real contact names for long. Showing the role is enough ("an HR contact").

Do you want the same plan for Build 2, 3 and 4 next? Then you'll have the whole 15-minute video in one script.

## You (2026-12-30 10:31)

lets practice and exectue build 1 and showing every tool used

### Claude (2026-12-30 10:31)

Checking that everything is ready, then I'll take you through it step by step:

_tools: shell_

### Claude (2026-12-30 10:31)

Everything is ready: the service and n8n are running, nothing else is busy, and the saved results from yesterday are fresh. I'm opening Build 1 for you:

_tools: execute_

### Claude (2026-12-30 10:31)

The Build 1 workflow is open in your browser. Go step by step, and after each step check what you see.

## Step 1: Start it
1. Click **Execute workflow** (bottom centre). If it asks for a trigger, choose **City form**.
2. A new tab opens with the **"Lead engine"** form:
   - **City:** Nürnberg
   - Leave **Radius km** and **Companies to check** empty.
3. Click **Submit**, then go back to the n8n tab.

**What you'll see:** the nodes turn green from left to right, each with a small number (how many items went through). It should take about **20–60 seconds**.

## Step 2: Click every tool (after it's all green)
Click each node one by one. The output appears on the right; switch to **Table** view, it's easiest to read.

| Click on | What to look at | Tool behind it |
|---|---|---|
| **City form** | your input (Nürnberg) | n8n form |
| **Run settings** | city, radius 25, limit 215 | n8n |
| **Python + Claude: find and score** | the list of companies: `score`, `fit`, `signals`, `pts_headcount`, `pts_canteen`… | job board API, OpenStreetMap, Claude web search, website reader, Claude fact check, scoring formula |
| **One row per company** | one row per company | n8n |
| **Google Sheets: save all leads** | same rows, now in the sheet | Google Sheets |
| **High score only** | only the top scores | n8n filter |
| **Zapier: new row triggers alert** | the rows written to the Alerts tab | Google Sheets → Zapier |
| **Top 10** | the 10 best | n8n code |
| **Claude: why contact them** | column `why_contact` | Claude |
| **Clay: check company size** | column `clay_check` ("agrees" / "check") | Clay |
| **Google Sheets: add the notes** | notes written to the sheet | Google Sheets |
| **Make: email me the top 10** | the answer from Make ("Accepted") | Make → Gmail |

## Step 3: Check the results outside n8n
1. **Google Sheet → Leads**: the scores and columns.
2. **Google Sheet → Alerts**: high-score rows.
3. **Gmail**: the email with the top 10 from Make, and maybe an alert from Zapier.
4. **Folder `output/`**: `top10_nuernberg.md`. Open it and find **Heinloth Transport** (2 signals with sources).

The big **"find and score"** step has tools you can't see in n8n: the job board, OpenStreetMap, the website reader and the fact check. When you write **"done"**, I'll show you from the log **what each of those did in your run** (how many job ads, how many websites, how many Claude calls), so you can explain it in the video.

If a node turns **red**, just tell me which one.

## You (2026-12-30 10:33)

how python claude scores companies and how zapier clay and make is used this in build one

### Claude (2026-12-30 10:34)

I'm checking the exact details in the code and the Make files, so the explanation is right:

_tools: shell_

_tools: shell_

### Claude (2026-12-30 10:34)

The most important point first: **Claude never gives the score.** Claude finds and reads facts, and Python calculates the score with a fixed formula, so the same facts always give the same score.

# 1. How Python + Claude score a company

### Claude's job: find facts, always with proof
For every company, Claude (Haiku) reads the website texts and job ads and fills in a form:
- How many people work **at this site**?
- Is there a **canteen**, or a meal allowance?
- **Industry**? Do people work **in the office**, hybrid or remote?
- A **contact person** and their role?
- **Buying signals**: hiring, growth, office move, new benefits, return to office, new food provider, funding?

For **every fact, Claude must copy the exact sentence** from the source. Then **Python checks whether that sentence really is on the page.** If not, the fact is thrown away. If something is missing, Claude searches the web, and that only counts if the page can be opened and contains the quote.

### Python's job: the score (100 points, all settings in `config.yaml`)
| Part | Max | How it's calculated |
|---|---|---|
| **People on site** | 25 | 100–500 people = full 25 · 50–99 = 70 % · 501–1000 = 80 % · over 1000 = 50 % · **under 50 = excluded**. Less sure numbers count less (medium ×0.85, low ×0.65). |
| **Canteen** | 20 | none mentioned or only a meal allowance = 20 · nothing found = 12 · canteen at some sites = 6 · **canteen = 0, and the total is capped at 45** |
| **Industry** | 10 | tech, consulting, finance, media, pharma = 10 · industry = 8 · other = 3 |
| **Office work** | 10 | on site = 10 · hybrid = 7 · unknown = 5 · remote = 0 |
| **Signals** | 30 | office move 13 · new food provider 13 · office/HR hiring 10 · growth 9 (5+ local job ads) · return to office 9 · new benefits 6 · funding 6. **Every 60 days a signal loses half its value**, and one without a date counts half. |
| **Contact** | 5 | HR/office = 5 · management = 4 · recruiter or board of a big group = 1.5 · none = 0 |

**Example, Heinloth Transport, 69.3:** 210 people = 25 · no canteen = 20 · logistics = 3 · partly on site = 5 · 2 signals (new hall + 12 job ads, both older, so less) = 11.3 · HR contact = 5.

Then it sorts: **"yes"** (clear fit), **"likely"**, **"check"**, **"no"** (with the reason, e.g. "no: canteen").

# 2. Zapier, Clay and Make in Build 1

### Zapier: the alert when a hot lead appears
1. In n8n, **"High score only"** lets through only companies with **60 points or more** (`alert_score` in `config.yaml`).
2. **"Zapier: new row triggers alert"** writes them into the **Alerts** tab of your Google Sheet.
3. Your **Zap** watches that tab: **new row → email to you**.

Each company is alerted only once. A re-run doesn't send the same alert again.

### Clay: a second opinion on company size
1. After **Top 10**, the node **"Clay: check company size"** sends the 10 website domains to **Clay's API** in **one** search (each result counts towards Clay's free monthly limit).
2. Clay answers with a size range per company, e.g. "201–500 employees".
3. Python compares it with our number:
   - **"agrees: Clay says 201–500"**
   - **"check: Clay says 11–50, we have 210"**, so a person should look
   - **"not found in Clay"**
4. The result is saved for 30 days, and if Clay fails, the run still continues without it.

**Why:** headcount is worth 25 points, so a second source protects the ranking.

### Make: emails you the top 10
You have **two Make scenarios** (files in `make/`):
1. **"Build 1 - Run finished email":** n8n's last node **"Make: email me the top 10"** sends the top 10 to a Make webhook. Make **combines them into one email** (company, score, why contact them) and sends it **through Gmail to you only**.
2. **"Build 1 - Weekly top 10 email":** runs in Make on its own, **reads the best rows from the Google Sheet**, and emails them to you, as a weekly summary for the sales team.

## In one sentence for the video
> "Claude finds and proves the facts, Python scores them with fixed rules, Clay double-checks the size, Zapier alerts me about hot leads, and Make emails me the top 10. Nothing goes to any company."

## You (2026-12-30 10:58)

now build 2 practice

### Claude (2026-12-30 10:58)

I'm reading the Build 2 workflow first: what the form asks, where it waits for you, and what goes to Lemlist. I want to be sure nothing can go to a company:

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2026-12-30 10:58)

Safety check passed: Lemlist only gets **@example.com** addresses (these can never receive mail), and the campaign is **paused** ("DRAFT, never launch"). Now the link to the start form:

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2026-12-30 10:59)

Everything checks out. I'm opening Build 2 for you:

_tools: execute_

### Claude (2026-12-30 10:59)

Build 2 is open in your browser and safe to practise: **Lemlist only gets fake @example.com addresses**, which can never receive mail, and the Lemlist campaign is **paused** and named "DRAFT, never launch". Test emails go **only to your Gmail**.

Build 2 has **3 parts**, and n8n stops and waits for you twice.

## Part A: write the messages (about 3–6 minutes)
1. Open **http://localhost:5678/form/bb-outreach** ("Bella&Bona: start Build 2"):
   - **City:** Nürnberg
   - **Messages:** **Write new messages**, so you see every tool. "Use the saved messages" skips Lemlist and Gemini.
   - Leave **Extra wish** empty, or try "write for office managers".
   - **Submit**.
2. Watch these nodes in n8n:

| Node | What happens | Tool |
|---|---|---|
| **Read leads → Top 10** | takes the 10 best companies from Build 1 | Google Sheets |
| **Python: collect the facts** | the checked facts per company + a fake @example.com address | Python |
| **Lemlist: clear old draft → add company** | puts each company into the paused campaign | Lemlist API |
| **Gemini writes** | waits 45 s while Lemlist's AI column (with your Gemini key) writes **5 messages**: email, LinkedIn request, email, LinkedIn message, email (days 1, 3, 6, 9, 14) | Lemlist + Gemini |
| **Lemlist: get messages → Put together** | fetches the texts | Lemlist API |
| **Claude: check and correct** | Python rules + Claude: no invented facts, length, tone; fixes them | Python + Claude |
| **Google Sheets: save drafts** | 50 messages into the **Outreach** tab. **Your earlier decisions are kept** | Google Sheets |
| **Lemlist: save checked text** | the corrected texts go back to Lemlist | Lemlist API |

## Part B: your approval (n8n waits for you)
3. The node **"Your approval"** pauses the run. Go to the **Google Sheet → Outreach** tab and read a few messages.
4. Set the **status** of 1 or 2 good emails to **approved**, for example step 1 of one company.
5. Back in n8n, open the approval form: click the **"Your approval"** node, or use the link n8n shows. Choose **"Continue with the messages I approved"** → Submit.
6. Then:
   - **Make: test email to me** sends approved **emails** to **your Gmail**, marked as a test.
   - LinkedIn messages get **"copy by hand"** (LinkedIn has no free sending API).
   - **Google Sheets: update status** sets the status to test sent or copy by hand.

## Part C: the voice call (you are the prospect)
7. n8n prepares the call (**Get the call page ready**) and waits again (**Wait for the voice call**).
8. Open **http://127.0.0.1:8765/call** in **Chrome**, allow the **microphone**, start the call and talk to the AI agent as if you were the HR manager. Try:
   - "Wir haben schon eine Kantine."
   - "Was kostet das?"
   - "Schicken Sie mir Infos per Mail."
   - Or agree to a tasting date.
9. End the call. **Claude: write call notes** creates status, next step and summary, then:
   - **Calls** tab: the call notes
   - **Leads** tab: the new status
   - **Outreach** tab: if the prospect says no or agrees to a meeting, the remaining messages get **stopped**

   **Mock the other companies** fills fake call results for the other 9, marked as mocked.

## Bonus: a reply (1 minute)
10. Open **http://localhost:5678/form/bb-reply**, enter Company **UmweltBank** and Reply "Danke, aber wir haben schon eine Kantine." → Submit. Claude sorts the reply, drafts an answer (**nothing is sent**), saves it in the **Replies** tab, and stops that company's sequence.

## Where to see everything
| Where | What |
|---|---|
| n8n → **Executions** | every step of the run |
| Sheet → **Outreach** | 50 messages, status per message |
| Sheet → **Calls**, **Replies**, **Leads** | call notes, replies, company status |
| **Gmail** | the test emails |
| **Lemlist** (app.lemlist.com) | the paused campaign with the 10 fake leads and texts |
| `output/outreach_nuernberg.md` | all messages, easy to read |

Start with **Part A** and write **"approval"** when n8n stops at "Your approval". I'll then help you pick good messages to approve. If anything turns **red**, tell me the node name.

## You (2026-12-30 11:14)

now practice build 3

### Claude (2026-12-30 11:15)

Before you start, I'm checking how Build 3's start options work, because the batch was stopped halfway:

_tools: shell_

### Claude (2026-12-30 11:15)

I'm tidying batch 1 first, so your practice shows the real state. **Nothing gets generated**: I only label the interrupted B1-04 honestly and rebuild the overview page from what exists:

_tools: shell_

_tools: execute_

### Claude (2026-12-30 11:15)

Build 3 is open in your browser. I tidied batch 1 first without generating anything: B1-04 is now labelled honestly as "interrupted, draft not checked", and the overview page is rebuilt (21 ads, 7 angles, 14 passed, 7 for review). Practise in 2 parts.

## Part A: one brief in, 3 finished ads out (about 5–8 minutes)
**Tip:** open **Terminal** and run this, so you see every tool working live (it's great for the video too):
```
tail -f "/Users/tarunkari/Projects/Projects_Opencode/Bella&bona_casestudy/cache/service.log"
```
1. Open **http://localhost:5678/form/bb-creatives**
2. Fill in:
   - **City:** Nürnberg
   - **What to make:** **One brief (fill in the fields below)**
   - **Persona:** Office Managerin in einer Steuerkanzlei mit 80 Leuten
   - **Angle:** Der Drucker, der um zwölf Hunger hat
   - **Hook:** Ich drucke. Ihr hungert.
   - **Format:** All three
   - Leave **Batch number** empty → **Submit**
3. What runs inside the node **"Python + Claude: make one brief"** (you see it in the Terminal log):

| Step | Tool | What it does |
|---|---|---|
| 1 | **Claude** | writes one story in 3 formats: image, 5 slides, 4 video scenes, post texts |
| 2 | **Python rules** | checks no reviews, no customers, no superlatives, no "we deliver in Nürnberg", ihr-form, lengths; Claude rewrites if needed |
| 3 | **Claude design** | draws the character (worried + happy face) and the graphics as vector art, then the animated video scenes |
| 4 | **Chrome** | renders image and carousel, and records the video frame by frame |
| 5 | **FFmpeg** | turns the frames into the MP4 |
| 6 | **Claude check** | looks at the finished ads; log line "check 1: text problems …, design problems …"; rewrites or redraws, up to 3 rounds |

4. Then **Google Sheets: save one brief** writes the rows into the **Creatives** tab.

**Where to see the ads:** open `output/creatives/nuernberg_batch_custom/index.html`. It shows image, carousel and video, with angle, persona, hook and check result. Also look at `creatives.csv` in the same folder.

## Part B: approval → test (mocked) → next batch (about 2 minutes, no new ads)
5. **Google Sheet → Creatives** tab: for **batch 1**, set **approval** to `approved` on a few ads (several already are).
6. Open the form again:
   - **City:** Nürnberg
   - **What to make:** **Test the approved creatives and plan the next batch**
   - **Batch number:** 1 → **Submit**
7. What happens:
   - **Python: test results (MOCK)** gives every approved ad €100 of made-up budget, clicks and leads, all marked **MOCK**.
   - The **Creatives** tab gets the test columns (`test_clicks`, `test_cost_per_qualified_eur`…).
   - The **Creative_Tests** tab gets a ranking per angle: winner = lowest cost per qualified lead. The top 3 are "scale", the bottom 3 "stop".
   - **Claude: next batch from the winners** writes **10 new briefs** (7 variations of the winners + 3 new angles) into the **Next_Briefs** tab and `output/creatives/nuernberg_batch_2/briefs.json`. **It only writes briefs, no ads.**

## Good to know
- In the **Creatives** tab, the rows for **B1-01 to B1-04 still show the older texts**, because the stopped batch never got to its save step. The files and `index.html` show the current state.
- Part A uses your Claude plan a little (about 5–10 calls). Part B uses only 1 call.

Start with **Part A** and tell me when it's done (or if a node turns red). Then I'll show you what to point at in the ads for the video.

## You (2026-12-30 11:54)

i build 3 it is waiting for human approval for me to get approved after tí approve n8n is completely stopping

### Claude (2026-12-30 11:54)

I'm looking at what happened in your last Build 3 runs:

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2026-12-30 11:55)

Found it. **This is how the workflow is built, not an error.** The approval works differently for one brief:

| What you start | What happens with approval |
|---|---|
| **30 creatives** (full batch) | n8n **waits** at "Your approval" and continues after you submit the approval form |
| **One brief** (your runs) | n8n **ends** after saving to the sheet. **You approve in the sheet**, then start the test **as its own run** |

So after a single brief, n8n is supposed to stop. The approval is the `approval` column in the **Creatives** tab, and the next step starts with the form.

## How to continue: approval → test → next batch
1. **Google Sheet → Creatives** tab: set **approval** to `approved` on a few **batch 1** ads (column `batch` = 1).
2. Open **http://localhost:5678/form/bb-creatives**:
   - **City:** Nürnberg
   - **What to make:** **Test the approved creatives and plan the next batch**
   - **Batch number:** **1**
   - **Submit**
3. In n8n you'll see: **Read creatives → Approved only → Python: test results (MOCK) → Google Sheets: results to Creatives → save ranking → Claude: next batch from the winners → save next briefs**.

**Results (about 2 minutes):**
- **Creatives** tab: new columns with mocked test numbers (`test_clicks`, `test_cost_per_qualified_eur`…, marked MOCK)
- **Creative_Tests** tab: the ranking per angle (scale / keep / stop)
- **Next_Briefs** tab: 10 new briefs from the winners

## One limit to know
**Your two single-brief ads can't go into the test.** They're saved as batch "custom", and the form's batch number only takes numbers (1, 2…). The test step uses **batch 1**. For practice and for the video that's fine: batch 1 has 21 ads across 7 angles.

For the video you can explain it like this:
> "For a single brief, approval happens in the sheet. In a full batch, n8n pauses and waits for my approval form."

Write **"test done"** when it has finished, and I'll check the ranking and the next briefs with you.

## You (2026-12-30 12:02)

now build 4 practice

### Claude (2026-12-30 12:02)

Checking that the page is live and Build 4 is running in n8n, and getting the node list:

_tools: shell_

_tools: shell_

### Claude (2026-12-30 12:02)

Everything is ready: the page is live, Build 4 is published, and n8n checks for new leads **every minute** (last check a moment ago). I'm opening the page and the workflow:

_tools: execute_

### Claude (2026-12-30 12:02)

Both tabs are open in your browser: the **lead page** and the **Build 4 workflow** in n8n. Unlike the other builds, **you don't press anything in n8n here.** You act as a website visitor, and n8n picks up the lead within about a minute.

## Step 1: Use the calculator as a visitor (2 minutes)
On **https://kantine-oder-lieferung.bb-fallstudie.workers.dev**:
1. **Mitarbeitende am Standort:** 120 · **Bürotage pro Woche:** 3 · **Wie viele essen mit?** e.g. 60 % · **Eigenanteil:** e.g. 3 €
2. Look at the result: **canteen vs. delivery**, costs per month, and the tax note (subsidy up to €7.80 with Sachbezugswert €4.70, "keine Steuerberatung").
3. Optional: open the **detail settings** (kitchen investment, rent, staff…). The result changes live.

## Step 2: Send the form
- **Name:** Test Lead 3
- **Firma:** Testfirma Fallstudie GmbH (always a made-up company)
- **Geschäftliche E-Mail:** your Gmail
- **Mitarbeitende am Standort:** 120 · **Standort:** Nürnberg
- **1st box (privacy): tick it.** It's required.
- **2nd box (contact for a tasting): tick it this time.** Then the follow-up email also contains the tasting invitation. Without it, the email only has the result (UWG §7).
- Click **"Auswertung schicken"**.

What happens on the page: the lead is saved in **Cloudflare D1**. A hidden spam trap and a limit of **5 entries per hour** protect the form.

## Step 3: Watch n8n (within 1 minute)
Go to the n8n tab → **Executions**. A new run appears; open it:

| Node | What it does | Tool |
|---|---|---|
| **Every minute** | starts the check | n8n schedule |
| **Cloudflare: new leads** | fetches new form entries and reserves them, so nobody gets 2 emails | Cloudflare D1 via Python |
| **Any new leads?** | goes on only if there's something new | n8n |
| **Python + Claude: match, rate, write email** | **matches** the company with Build 1 · **rates** it with fixed rules (50+ people, region Nürnberg, company email, no canteen) · **Claude** writes a note for sales · builds the follow-up email | Python + Claude |
| **Google Sheets: save to Inbound** | the lead in the **Inbound** tab | Google Sheets |
| **Tell Cloudflare: saved** | marks the lead as done in D1 | Cloudflare |
| **Google Sheets: status in Leads** | the company in the **Leads** tab, with `fit = inbound` | Google Sheets |
| **Known from Build 2? → Python: cold messages to stop → stop sequence** | if Build 2 was already writing to this company, those cold messages are **stopped**, because the lead came on its own | Python + Google Sheets |
| **Make: follow-up email → Email status** | the email goes to **your Gmail only**, and its status is saved | Make → Gmail |

## Step 4: Check the results
1. **Gmail:** "Eure Auswertung: Kantine oder Lieferung? (Testfirma Fallstudie GmbH)", with your numbers and the tasting invitation (because you ticked box 2).
2. **Google Sheet → Inbound:** qualification, Claude's note, `utm` source, `email_status = sent`.
3. **Google Sheet → Leads:** the row with `fit = inbound`.

**Your result will say "check", not "qualified",** because a Gmail address is a private address and a person should look. That's intended. You can say it in the video:
> "Private email addresses are never auto-qualified."

## Bonus for the video: the ad → lead link
Open the page with an ad code, for example:
**https://kantine-oder-lieferung.bb-fallstudie.workers.dev/?utm_content=B1-01-IMG**
The **Inbound** row then shows which Build 3 ad brought the lead. That's how the Build 3 test would measure the cost per qualified lead.

Write **"sent"** after you submit, and I'll check that every step went green.

## You (2026-12-30 12:06)

## Numbers and 30-day plan

One page, no more. Put real numbers on the engine you built.

- **Budget:** what you would spend in 30 days to get 20 qualified leads, split between tools, ads and other costs.
- **Funnel:** companies found → contacted → replied → qualified, with the conversion rate you assume at each step and why.
- **Cost per qualified lead:** your estimate, and what you would do if it came in twice as high.
- **Monthly running cost** of the four builds at that volume.
- **30-day plan:** what you launch in week 1, 2, 3 and 4, and the three experiments you would run first.
- **Compliance:** where GDPR and the German rules on calls and emails (UWG §7) limit what your engine can do, and how you would handle it.

build this

### Claude (2026-12-30 12:07)

I'm collecting the real numbers from your engine first (runs, conversion, Claude costs), so the page is based on measured values and not guesses:

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2026-12-30 12:08)

I'm measuring what one Claude call of each type costs at API list price (2 small test calls), so the running cost is based on measurements:

_tools: shell_

### Claude (2026-12-30 12:09)

Measured: a Haiku research call costs **$0.05**, a Sonnet web search **$0.22** at API list price. Now I'm checking current prices of the tools that would be paid at real volume:

_tools: mcp__opencode__websearch_

_tools: mcp__opencode__websearch_

_tools: mcp__opencode__websearch_

_tools: write_

_tools: shell_

### Claude (2026-12-30 12:11)

Two pages, so it's too long. I'm measuring how much it overflows:

_tools: shell_

_tools: shell_

### Claude (2026-12-30 12:12)

It fits now. Rendering the PDF and looking at it myself:

_tools: shell_

_tools: read_

_tools: shell_

### Claude (2026-12-30 12:12)

The one-page numbers and 30-day plan is done and fits on **one A4 page**: `plan/numbers_30_day_plan.pdf`, with the HTML source next to it. The README now links to it instead of "add link".

**The main result:** about **€2,865 for 20 qualified leads**, so roughly **€143 per qualified lead**.

## How the 20 leads come together
| Source | Qualified leads | Cost per lead |
|---|---|---|
| **Outbound** (Build 1 → 2): 644 companies → 206 fit → 150 contacted → 27 replies | **12** | about €30, plus about 35 hours of your time |
| **LinkedIn** lead forms, €1,800 | **6** | €300 |
| **Meta**, €600 | **2** | €300 |

- **Budget split:** 83 % ads, 8 % tools, 8 % letters (150 letters with a tasting voucher).
- **Running cost of the four builds:** about **€240/month** (about €140 without Lemlist). Today it's €0, because everything runs on free plans and your Claude Pro plan.
- **If the cost per lead doubles:** find the step that broke using the ad codes, stop the 3 weakest angles, shift money to outbound, and pause any channel above €400 per lead after €800 spent.

## Where the numbers come from
- **From your Build 1 run:** 644 candidate companies, 32 % fit, 91 % with an HR or management contact. Claude costs about €0.10 per company checked; I measured this with 2 test calls.
- **From current 2026 sources:** LinkedIn costs in DACH (Kiin Labs benchmarks) and the Lemlist and Hetzner prices.
- **Assumptions, marked as such:** reply rate 18 %, 45 % of replies qualified, and the qualified share of form leads.

## Two things you should know before presenting it
1. **The compliance section changes how Build 2 can be used.** Under UWG §7, advertising emails need prior consent, even between businesses. So the plan uses **no cold emails**: first contact is a letter, LinkedIn or a call from a person. The **AI voice agent** only calls people who asked for a call, and says it's an AI. Expect a question about this in the interview.
2. **This section clashes with the public GitHub repo.** It says contact data is handled carefully, while the repo publishes real contact names. Reviewers may notice. It's your decision; emptying the `contact_name` column would remove the conflict.

The legal points aren't legal advice; the page itself says they should be checked with a lawyer before launch.

## You (2026-12-30 12:17)

now give me deatiled script for 15 minutes coersing everything

## You (2026-12-30 12:17)

[Request interrupted by user]

## You (2026-12-30 12:17)

now give me deatiled script for 15 minutes covering  everything

### Claude (2026-12-30 12:18)

I'm saving the script as a file as well (`plan/demo_script.md`), so you can keep it open next to the screen while recording:

_tools: write_

### Claude (2026-12-30 12:18)

The full script is saved as `plan/demo_script.md`: word-for-word lines to say, what to click, and timings. It runs **14:40**, which leaves 20 seconds of buffer. Here's the overview:

## Timeline
| Time | Part | What you show | Live or prepared |
|---|---|---|---|
| **0:00–0:40** | Intro | README | prepared |
| **0:40–3:40** | **Build 1** | form run → "find and score" → Heinloth (69 points, 2 signals) and NuernbergMesse (canteen, capped at 45) → Leads tab → Claude note, Clay, Make email | **live** (about 30 s) |
| **3:40–7:10** | **Build 2** | Lemlist (paused, fake addresses) → Gemini writes → Claude check → your approval → test email → **voice call (about 75 s)** → call notes in the CRM → reply form | messages prepared, **call live** |
| **7:10–10:10** | **Build 3** | index.html: B1-01 as image, carousel, video → how it's made → check results → mocked test → ranking → next briefs | prepared |
| **10:10–12:10** | **Build 4** | calculator → form with `?utm_content=B1-01-IMG` → n8n run → Inbound tab → follow-up email | **live** (about 1 min) |
| **12:10–14:00** | **Numbers page** | funnel 12 + 6 + 2, budget €2,865, €143 per lead, €240/month, weeks 1–4, 3 experiments, compliance | prepared |
| **14:00–14:40** | Close | tools used, tried and proposed; what's mocked; how the live-round change works | prepared |

## The 5 sentences that matter most
1. **Intro:** "Nothing was sent to any real company, and everything mocked is labelled."
2. **Build 1:** "Claude must quote the source for every fact, and Python throws away any fact whose quote isn't on the page. The score itself is fixed rules, no AI."
3. **Build 2:** "In Germany, advertising email needs prior consent, even B2B (UWG §7). So in real use, first contact is a letter, LinkedIn or a call by a person." This matches your numbers page.
4. **Build 3:** "The test numbers are mocked and marked MOCK; real ones would come from the ad accounts, matched by each ad's code."
5. **Close:** "A new city is one field in the Build 1 form, a new persona one field in the Build 3 form." That prepares you for the live round.

## How to record it
- **Before recording:** run the slow parts (Build 2 messages with 1–2 approved, and one Build 3 brief), then show their results. Only Build 1, the voice call and Build 4 run live.
- **Record each part separately** with **Cmd+Shift+5** → "Record Entire Screen" → Options → Microphone. Then join and trim them in **iMovie** (free). If one part goes wrong, you only redo that part.
- Turn on **Do Not Disturb** and set the browser to **125 %** zoom.
- On screen, show contact **roles**, not real names.
- If you run over 15:00, shorten the Build 3 "honesty" part and the reply form first.

The script states the Build 3 gap openly: the batch makes 30 ads across 10 angles, but you stopped at 21 ads and 7 angles. **Saying it yourself works better than a reviewer finding it.**

Do you want a practice run of a segment, for example the voice call, so you know what the agent will say?

## You (2026-12-30 12:57)

push my entire project to github

### Claude (2026-12-30 12:58)

Before anything goes online, I'm checking Git, your GitHub login, and once more for keys in the new files:

_tools: shell_

_tools: shell_

_tools: question_

### Claude (2026-12-30 18:27)

Installing the GitHub tool now:

_tools: shell_

### Claude (2026-12-30 18:27)

The GitHub tool is installed (version 2.108). Now **your one step: logging in.**

1. Open **Terminal** and run:
   ```
   gh auth login --hostname github.com --git-protocol https --web
   ```
2. If it asks **"Authenticate Git with your GitHub credentials?"**, answer **Yes**.
3. It shows a **code** (like `ABCD-1234`). Press **Enter**, and your browser opens GitHub.
4. Log in to GitHub, enter the code, and click **Authorize**.
5. Terminal shows **"✓ Logged in as …"**.

Then write **"logged in"**. After that I'll do the rest:
- create the **public** repository **`bella-bona-case-study`** (tell me if you want a different name)
- make the commit and push all 165 files
- check on GitHub that the README shows correctly and that `.env` and your recordings are really not there

You didn't answer the email question, so I'll use your **GitHub no-reply address** for the commits. Your Gmail then stays private. Tell me if you'd rather have your Gmail.

## You (2026-12-30 18:29)

logged in

_tools: shell_

### Claude (2026-12-30 18:29)

You're logged in as **TarunKari**, and the repository doesn't exist yet. I'm creating it, committing, and pushing:

_tools: shell_

_tools: shell_

### Claude (2026-12-30 18:31)

Pushed. Now I'm checking on GitHub itself that everything is there and nothing secret got through:

_tools: shell_

### Claude (2026-12-30 18:31)

Your project is on GitHub and public: **https://github.com/TarunKari/bella-bona-case-study**

## What I checked on GitHub itself
- **All 165 files** are there, on the branch `main`.
- **No secret files:** no `.env`, no `cache/`, no voice recordings, no tool folders (0 found).
- The **README** is the start page, and the **numbers page PDF** opens.
- The commits show **"Tarun Kari"** with your GitHub no-reply address, so your Gmail isn't in the commit history.

## Still for you
1. **Make the Google Sheet public**, or the README's Sheet link won't open for reviewers: Sheet → **Share** → **General access: "Anyone with the link" → Viewer**. If you want, delete your Gmail from the **Inbound** tab first.
2. **The video link:** when the demo video is uploaded (e.g. YouTube "Unlisted"), give me the link. I'll put it in the README and push the update.

Later changes are easy. Tell me what changed, and I'll commit and push it (you're now logged in on your Mac).

## You (2026-12-30 18:33)

what should i do next

### Claude (2026-12-30 18:33)

You're close to done. The builds, the numbers page, the script and GitHub are ready. What's left, in order:

## 1. Quick fixes (about 10 minutes)
- **Make the Google Sheet public:** Share → "Anyone with the link" → **Viewer**, so the README link works for reviewers.
- **Invalidate your old Hugging Face token** (huggingface.co → Settings → Access Tokens → delete). It was pasted into this chat earlier, and Build 3 no longer uses it. I can also remove the unused `HF_TOKEN` and `NVIDIA_API_KEY` lines from `.env`; just say "clean .env".
- **Check your Gmail:** did the Build 4 follow-up email ("Eure Auswertung: Kantine oder Lieferung?") arrive? That's still unconfirmed.

## 2. One full practice of Build 2 (about 20 minutes)
It's the only build you haven't run to the end yet, and the video has to include a call **with you as the prospect**.
- Run Part A (messages) → approve 1–2 emails → check the test email in Gmail → **do the voice call** → check the Calls tab.
- Look at the approvals in the **Outreach** tab. Some were set by me during testing, so set the ones you want yourself.

## 3. Record the video (1–2 hours with retakes)
- Use `plan/demo_script.md`: **one segment per part**, with Cmd+Shift+5 and the microphone on.
- Run the slow parts beforehand (Build 2 messages, one Build 3 brief). Only Build 1, the voice call and Build 4 run live.
- Join the segments in **iMovie**, check that it's **under 15:00**, and upload to YouTube as **"Unlisted"**.
- Send me the link, and I'll add it to the README and push.

## 4. Final check as a reviewer (10 minutes)
- Open **https://github.com/TarunKari/bella-bona-case-study** in a **private browser window**, with no login. Check that the README, the Sheet link, the Build 4 page, the PDF and the video link open.

## 5. Submit
- Send Bella&Bona: **video link + GitHub link**. The repo contains the workflow exports, outputs, numbers page and the tools list.
- If you want, I'll draft the short submission email. You send it yourself.

## 6. Prepare for the live round
- They'll change one thing (city or persona). Practise it once: **Build 1 with City: Leipzig**, and **Build 3 "One brief"** with a new persona.
- Keep **n8n and the service running** on the day of the live round.

**One question:** when is your deadline (5 days after you received the case study), and do you know the date of the live round? Your Lemlist trial ends on **12 January**, so Build 2 has to be shown before then.

## You (2026-12-30 18:35)

what and all i need to send to bella bona

### Claude (2026-12-30 18:35)

Bella&Bona asked for **5 things**. You can send them all with **two links**, the video and the GitHub repo, plus the numbers page as a PDF attachment.

## What they asked for and where it is
| # | Required | What you send | Where |
|---|---|---|---|
| 1 | **Demo video, max. 15 min** | YouTube link ("Unlisted") | still to record (`plan/demo_script.md`) |
| 2 | **Workflow exports / links** | the 4 n8n files | GitHub → `n8n/` (build1 to build4) |
| 3 | **Outputs** | lead list, messages, ads, inbound | GitHub → `output/` + the public Google Sheet |
| 4 | **Numbers page (one page)** | PDF | GitHub → `plan/numbers_30_day_plan.pdf` (also attach it to the email) |
| 5 | **Tools used vs. only proposed** | the list | GitHub README → section "Tools" |

## What must be visible in the video
They check for these specifically:
- **Build 1:** 50+ real Nürnberg companies, visible scoring, at least 2 signals, re-runnable for another city
- **Build 2:** sequences for the top 10, the **voice call recording with you as the prospect**, CRM status, your approval
- **Build 3:** brief → finished ads, 3 formats, quality check, the folder with angle/persona/hook, testing and how winners feed the next batch
- **Build 4:** the public page, data going into the sheet/CRM, the follow-up email, **a test submission**

## Outputs in detail (for your own check)
- **Build 1:** `output/leads_nuernberg.csv` (175 companies), `top10_nuernberg.md`, Leipzig as second city
- **Build 2:** `output/outreach_nuernberg.md` / `.csv`; Sheet tabs Outreach, Calls, Replies
- **Build 3:** `output/creatives/nuernberg_batch_1/` (index.html, creatives.csv, 21 ads), `TESTING_PLAN.md`; Sheet tabs Creatives, Creative_Tests, Next_Briefs
- **Build 4:** the live page + Sheet tab Inbound

## Draft email (you send it yourself)
> **Subject:** AI Growth Intern case study: Tarun Kari
>
> Hi [Name],
>
> here is my case study submission:
>
> - **Demo video (14:40):** [YouTube link]
> - **Everything else (workflows, outputs, tools list):** https://github.com/TarunKari/bella-bona-case-study
> - **Numbers page and 30-day plan:** attached as PDF (also in the repo under `plan/`)
> - **CRM (Google Sheet, read only):** [Sheet link]
> - **Build 4 lead magnet (live):** https://kantine-oder-lieferung.bb-fallstudie.workers.dev
>
> All four builds run on free tools. Nothing was sent to any real company: emails only went to my own test inbox, and Lemlist only used fake addresses. Mocked parts, such as the ad test results, are labelled in the data and listed in the README.
>
> I'm looking forward to the live round.
>
> Best regards,
> Tarun Kari

## Before you send
1. Record the video and upload it; send me the link, and I'll put it into the README.
2. Make the Google Sheet public, then paste its link into the email.
3. Open the GitHub repo in a **private window** and check that every link works.
4. Attach the PDF and send the email to the address from the case study.

## You (2026-12-30 18:37)

https://www.loom.com/share/d2abb668eb83417c86b30b383a23ae24

https://docs.google.com/spreadsheets/d/1RHSIYCmK0Vsz-V86mjilx9Box4-56Vho5o7YCXP9iyQ/edit?usp=sharing

and what pdf should i attach

### Claude (2026-12-30 18:37)

I'm adding both links to the README. First I'm checking that both are really public, the way a reviewer without a login would see them:

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2026-12-30 18:38)

The push was rejected: GitHub has a change that isn't on your Mac. Maybe you edited something directly on GitHub. I'm checking what it is before merging anything:

_tools: shell_

_tools: shell_

### Claude (2026-12-30 18:38)

Done. The README on GitHub now shows **the Loom video and the Sheet link**. The demo script stays private: GitHub keeps your deletion, the script is still on your Mac, and it won't be uploaded again.

## The PDF to attach
**Only one:** the numbers page.
`/Users/tarunkari/Projects/Projects_Opencode/Bella&bona_casestudy/plan/numbers_30_day_plan.pdf`

In Finder: your project folder → **plan** → **numbers_30_day_plan.pdf**. It's exactly one A4 page, as required. Everything else is reached through the links.

## Before sending: the video is too long
**21:49 instead of max. 15:00**, so you need to cut about **7 minutes**.

**Option A: trim in Loom** (fastest). Open the video → **Edit** → **Trim** and cut out:
- **Waiting time** (nodes running, the 45-second Gemini wait, n8n loading). That's often 2–3 minutes on its own.
- **Repeated explanations** and long scrolling through tables.
- In Build 3, keep only **one ad** (B1-01) in all 3 formats.

**Option B: re-record** with the timings from the script: Build 1 3:00 · Build 2 3:30 · Build 3 3:00 · Build 4 2:00 · numbers 1:50 · intro and close 1:20. Run the slow parts beforehand.

If trimming changes the link, send me the new one and I'll update the README.

## Your email after that
Use the draft from before with:
- **Video:** your Loom link
- **Sheet:** https://docs.google.com/spreadsheets/d/1RHSIYCmK0Vsz-V86mjilx9Box4-56Vho5o7YCXP9iyQ/edit?usp=sharing
- **GitHub:** https://github.com/TarunKari/bella-bona-case-study
- **Attachment:** `numbers_30_day_plan.pdf`

## You (2026-12-30 18:39)

give me email script

### Claude (2026-12-30 18:40)

Here's the email with all your links filled in. Only **[Name]** and the video duration are left for you:

---

**Subject:** AI Growth Intern case study: Tarun Kari

Hi [Name],

please find my case study submission below.

- **Demo video ([duration] min):** https://www.loom.com/share/d2abb668eb83417c86b30b383a23ae24
- **GitHub repository** (all four n8n workflows, outputs, tools used vs. proposed): https://github.com/TarunKari/bella-bona-case-study
- **CRM (Google Sheet, read only):** https://docs.google.com/spreadsheets/d/1RHSIYCmK0Vsz-V86mjilx9Box4-56Vho5o7YCXP9iyQ/edit?usp=sharing
- **Build 4 lead magnet (live):** https://kantine-oder-lieferung.bb-fallstudie.workers.dev
- **Numbers page and 30-day plan:** attached as PDF (also in the repository under `plan/`)

What I built:
1. **Lead engine:** finds and scores companies in any city. 175 companies checked in Nürnberg, 56 good fits, every score point and signal with its source.
2. **Outreach:** five-step sequences for the top 10, human approval, an AI voice agent and CRM updates.
3. **Creative engine:** a brief becomes an image, a carousel and a video, with an automatic quality check and a test loop that feeds the winners into the next batch.
4. **Inbound:** a canteen-vs-delivery calculator that puts leads into the CRM and sends a follow-up email.

All four builds run on free tools. Nothing was sent to any real company: emails only went to my own test inbox, and Lemlist only used fake addresses. Mocked parts, such as the ad test results, are labelled in the data and listed in the README.

I'm looking forward to the live round.

Best regards,
Tarun Kari

---

## Before you press send
1. **Replace [Name]** with the contact person from the case study, or use "Hi Bella&Bona team".
2. **Attach** `plan/numbers_30_day_plan.pdf`.
3. **Video:** shorten it to **15:00 or less** first (it's 21:49 now), then put the real duration in place of **[duration]**. If the Loom link changes after trimming, use the new one, and send it to me so I can update the README.
4. Open every link once in a **private browser window** to make sure they work without a login.

## You (2026-12-31 15:28)

The server restarted while you were working. Continue from where you left off without repeating completed work.

### Claude (2026-12-31 15:28)

The restart stopped n8n and the local service, and Build 4 needs both to pick up new leads from the live page. I'm checking and starting them again:

_tools: shell_

### Claude (2026-12-31 15:28)

Both are down. Starting them again as lasting background processes:

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2026-12-31 15:29)

Everything is running again after the restart. Nothing was lost, and none of your files changed.

- **The local service** is running.
- **n8n** is running, and Builds 2, 3 and 4 are published again.
- **Build 4** already checked for new leads successfully. Anyone who filled in the calculator page during the downtime was saved by Cloudflare and has now been picked up.
- Build 1 shows as "not published", which is normal: you start it from the editor with **Execute workflow**.

The email I wrote before the restart is unchanged. Your remaining steps:
1. **Shorten the video** to 15:00 or less (it's 21:49 now).
2. **If the Loom link changes**, send it to me so I can update the README.
3. **Fill in** the name and the video duration, **attach** `plan/numbers_30_day_plan.pdf`, and send the email.

Keep the Mac awake until the live round. If it restarts again, tell me and I'll start both again.

## You (2027-01-01 19:09)

The server restarted while you were working. Continue from where you left off without repeating completed work.



The server restarted while you were working. Continue from where you left off without repeating completed work.

_tools: shell_

_tools: shell_

_tools: shell_

_tools: shell_

### Claude (2027-01-01 19:10)

After the second restart, both parts are running again:

- **The local service** is running.
- **n8n** is running, and **Build 4** checked the lead page successfully again just now.
- **Nothing was lost.** Your files, the GitHub repo and the Sheet are unchanged. Entries made on the lead page during the downtime wait in Cloudflare and get picked up now.

The restarts stop n8n and the service each time. **Before the live round and before any recording,** check that both are running: open **http://localhost:5678**; if it doesn't load, tell me and I'll start them again.

What's left for you is unchanged:
1. Shorten the video to **15:00 or less** (it's 21:49 now), and send me the new Loom link if it changes.
2. Fill in the name and the video duration in the email, attach `plan/numbers_30_day_plan.pdf`, and send it.

## You (2027-01-01 20:01)

give me this session file

_tools: shell_

_tools: shell_

_tools: shell_
