"""Verify the speaking club: club-night structure, the meeting report
(synthetic + a real end-to-end meeting), history integration, and deep links."""
import os
import subprocess
import sys
import urllib.parse
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
SHOT = "/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/a94c9853-38c7-4bcd-b794-49a72b4155bb/scratchpad"

FAILS = []
def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: FAILS.append(name)

BAD_REPORT = """({
  band:"B1", band_label:"Pengguna bebas · independent user", delivery:64, content:52, overall:59,
  segments:2, language:"ms", speech_seconds:88, window:[60,120],
  topic:{theme:"Kesihatan",
         question:"Bagaimana rakyat Malaysia boleh hidup lebih sihat tanpa membeli apa-apa? Kongsikan idea anda."},
  avg:{wpm:104, filler_count:6, pause_count:1, clarity_pct:82, content_score:52},
  turn_detail:[
    {text:"Saya rasa rakyat Malaysia boleh bersenam di taman setiap pagi tanpa bayaran", wpm:112, filler_count:4, pause_count:1, clarity_pct:80, content_score:50},
    {text:"Selain itu, kita boleh minum air suam dan tidur cukup setiap hari", wpm:96, filler_count:8, pause_count:1, clarity_pct:84, content_score:54}]
})"""
STRONG_REPORT = """({
  band:"C1", band_label:"Pengguna lancar · fluent user", delivery:93, content:91, overall:92,
  segments:3, language:"ms", speech_seconds:105, window:[60,120],
  topic:{theme:"Kesihatan",
         question:"Bagaimana rakyat Malaysia boleh hidup lebih sihat tanpa membeli apa-apa? Kongsikan idea anda."},
  avg:{wpm:135, filler_count:0, pause_count:0, clarity_pct:95, content_score:91},
  turn_detail:[{text:"Opening, example, close — done.", wpm:135, filler_count:0, pause_count:0, clarity_pct:95, content_score:91}]
})"""
EMPTY_REPORT = """({
  band:"A1", band_label:"Pengguna baru · beginner", delivery:0, content:0, overall:0,
  segments:0, language:"ms", speech_seconds:0, window:[60,120],
  topic:{theme:"Kesihatan",
         question:"Bagaimana rakyat Malaysia boleh hidup lebih sihat tanpa membeli apa-apa? Kongsikan idea anda."},
  avg:{wpm:0, filler_count:0, pause_count:0, clarity_pct:0, content_score:0},
  turn_detail:[]
})"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    errs, bad404 = [], []
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad404.append((r.url, r.request.resource_type)) if r.status == 404 else None)

    # ---------- A. the room is the club-night room ----------
    pg.goto(f"{BASE}/live.html", wait_until="networkidle")
    pg.wait_for_timeout(400)
    a = pg.evaluate("""() => ({
      brand: document.querySelector('.brand small').textContent,
      navClub: !!document.querySelector('.navlink.active') && document.querySelector('.navlink.active').textContent==='The Podium',
      noModePills: !document.getElementById('modePills'),
      noPersonaPills: !document.getElementById('personaPills'),
      langPills: document.getElementById('langPills').children.length,
      activeLang: (document.querySelector('#langPills button.active')||{}).textContent,
      briefHidden: document.getElementById('clubBrief').classList.contains('hidden'),
      howVisible: !document.getElementById('howCard').classList.contains('hidden'),
      howText: document.getElementById('howCard').textContent,
      rosterPreview: document.getElementById('roster').textContent,
      reportFn: typeof renderMeetingReport,
      stopLabel: document.getElementById('stopBtn').textContent.trim(),
      title: document.querySelector('h1').textContent,
      pageTitle: document.title,
      eyebrow: document.querySelector('.badge').textContent,
    })""")
    ok(a["brand"] == "The Podium", f"A: brand says The Podium ({a['brand']!r})")
    ok("Malam Kelab" not in a["pageTitle"] and "Club Night" not in a["pageTitle"] and "The Podium" in a["pageTitle"],
       f"A: browser tab title names The Podium, no leftover BM/gloss ({a['pageTitle']!r})")
    ok("The Podium" not in a["title"] and len(a["eyebrow"].strip()) <= 30,
       f"A: the learner is the headline, the venue is only a small label ({a['eyebrow']!r})")
    ok("Table Topics speaker" in a["title"], f"A: headline puts the learner on the programme ({a['title']!r})")
    ok(a["navClub"], "A: active nav is The Podium")
    ok(a["noModePills"] and a["noPersonaPills"], "A: interview-coach mode + persona pills removed")
    ok(a["langPills"] == 2, f"A: language pills only ({a['langPills']})")
    ok("malay" in a["activeLang"].lower(), f"A: Bahasa Malaysia is the default language ({a['activeLang']!r})")
    ok(a["briefHidden"] and a["howVisible"], "A: brief hidden pre-start, how-it-works visible")
    ok("Bahasa Malaysia" in a["howText"], "A: how-it-works says the meeting runs in BM")
    ok("Ahmad" in a["rosterPreview"] and "Ah-Counter" in a["rosterPreview"],
       "A: roster previews the club roles")
    ok(a["reportFn"] == "function", "A: renderMeetingReport is exposed")
    ok("report" in a["stopLabel"].lower() and "meeting" in a["stopLabel"].lower(),
       f"A: end button promises the meeting report ({a['stopLabel']!r})")

    # ---------- B. the report itself (synthetic payloads) ----------
    r1 = pg.evaluate(f"""() => {{
      renderMeetingReport({BAD_REPORT});
      const fill = document.querySelectorAll('.pi-fill');
      return {{
        visible: !document.getElementById('meetingReport').classList.contains('hidden'),
        stageHidden: document.getElementById('liveStage').classList.contains('hidden'),
        band: document.querySelector('#meetingReport .band-value').textContent,
        label: document.querySelector('#meetingReport .sub').textContent,
        pi: [fill[0].style.width, fill[1].style.width],
        piLabels: [...document.querySelectorAll('.pi-row > span')].map(x => x.textContent),
        metrics: document.querySelectorAll('#meetingReport .metric').length,
        metricLabels: [...document.querySelectorAll('#meetingReport .metric-label')].map(x => x.textContent),
        rows: [...document.querySelectorAll('#meetingReport .report-table tr')]
          .filter(tr => {{ const td = tr.querySelector('td'); return td && !td.hasAttribute('colspan'); }}).length,
        notes: document.querySelector('.notes-list').textContent,
        drill: (document.querySelectorAll('#meetingReport .row a.btn')[1]||{{}}).getAttribute ? document.querySelectorAll('#meetingReport .row a.btn')[1].getAttribute('href') : null,
        drillLabel: (document.querySelectorAll('#meetingReport .row a.btn')[1]||{{}}).textContent ? document.querySelectorAll('#meetingReport .row a.btn')[1].textContent.trim() : null,
        again: document.querySelectorAll('#meetingReport .row a.btn')[0].getAttribute('href'),
        bench: !!document.querySelector('#meetingReport .bench-zone'),
      }};
    }}""")
    ok(r1["visible"] and r1["stageHidden"], "B: report replaces the stage")
    ok(r1["band"] == "B1" and "Pengguna bebas" in r1["label"] and "2 passes" in r1["label"],
       f"B: level B1 · label + pass count ({r1['band']!r}, {r1['label']!r})")
    ok(r1["pi"] == ["64%", "52%"], f"B: Pengucapan/Kandungan bars at real values ({r1['pi']})")
    ok(r1["piLabels"] == ["Pengucapan · Delivery", "Kandungan · Content"],
       f"B: delivery/content axes labelled bilingually ({r1['piLabels']})")
    ok(r1["metrics"] == 5 and r1["bench"], f"B: 5 role metrics incl. pace bench ({r1['metrics']})")
    ok(any("Ah-Counter" in m for m in r1["metricLabels"]) and any("Timer" in m for m in r1["metricLabels"]),
       f"B: metrics carry their role labels ({r1['metricLabels']})")
    ok(r1["rows"] == 2 and "taman" in pg.evaluate("() => document.querySelector('.turn-cell').textContent"),
       f"B: one row per spoken pass, with the words ({r1['rows']})")
    ok("passes at the mic" in r1["notes"] and "filler words per pass" in r1["notes"],
       "B: evaluator notes name the pass count + the filler problem")
    ok(r1["drill"] == "/?mode=practice" and "filler" in r1["drillLabel"].lower(),
       f"B: weakest-skill drill button routes correctly ({r1['drill']} · {r1['drillLabel']!r})")
    ok(r1["again"] == "/live.html", "B: another-table-topic restarts the room")

    r2 = pg.evaluate(f"""() => {{
      renderMeetingReport({STRONG_REPORT});
      const btns = [...document.querySelectorAll('#meetingReport .row a.btn')];
      return {{ n: btns.length, notes: document.querySelector('.notes-list').textContent }};
    }}""")
    ok(r2["n"] == 2 and "proper Table Topic" in r2["notes"],
       f"B: strong meeting -> praise, no drill button ({r2['n']} buttons)")

    r3 = pg.evaluate(f"""() => {{
      renderMeetingReport({EMPTY_REPORT});
      return {{
        row: document.querySelector('.turn-cell').textContent,
        notes: document.querySelector('.notes-list').textContent,
        band: document.querySelector('#meetingReport .band-value').textContent,
      }};
    }}""")
    ok("never took the floor" in r3["row"] and "hardest part of any Table Topic" in r3["notes"],
       "B: zero-pass meeting -> honest empty state + how to start next time")

    pg.evaluate(f"renderMeetingReport({BAD_REPORT})")
    pg.wait_for_timeout(300)
    pg.screenshot(path=f"{SHOT}/meeting-report-desktop.png", full_page=True)

    m = b.new_page(viewport={"width": 450, "height": 900})
    m.goto(f"{BASE}/live.html", wait_until="networkidle")
    m.evaluate(f"renderMeetingReport({BAD_REPORT})")
    m.wait_for_timeout(300)
    m.screenshot(path=f"{SHOT}/meeting-report-mobile.png", full_page=True)
    ok(m.evaluate("() => document.documentElement.scrollWidth <= 451"), "B: report fits mobile width")
    m.close()

    # ---------- C. a real meeting, end to end ----------
    # The "learner" is a wav of real Malay speech generated by our own Revolab
    # TTS, fed to Chromium as a fake microphone — so this exercises the real
    # path: LiveKit connect -> Ahmad's opener (TTS, BM) -> VAD -> Revolab STT
    # -> vLLM host bridge -> End -> meeting report over the data channel
    # the data channel -> history rows.
    speech = ("Pada pendapat saya, rakyat Malaysia boleh hidup lebih sihat tanpa membeli apa-apa "
              "kerana banyak cara percuma ada di sekeliling kita. Sebagai contoh, setiap pagi kita "
              "boleh bersenam di taman berhampiran rumah, minum air suam, dan tidur yang cukup. "
              "Perkara ini tidak perlukan wang, hanya disiplin sahaja.")
    wav = f"{SHOT}/meeting-speech.wav"
    mp3 = f"{SHOT}/meeting-speech.mp3"
    speak_url = f"{BASE}/api/speak?text={urllib.parse.quote(speech)}&language=ms&persona=coach"
    fetched = False
    for attempt in range(3):  # streaming TTS occasionally drops mid-chunk — retry
        try:
            urllib.request.urlretrieve(speak_url, mp3)
            fetched = True
            break
        except Exception:
            pass
    # an out-of-quota 402 surfaces as a 200 with an empty stream — anything
    # tiny means there is no voice to run a real meeting with
    tts_ok = fetched and os.path.getsize(mp3) > 2000

    if not tts_ok:
        print("SKIP C: Revolab TTS returned no audio (account out of quota, 402 upstream).")
        print("       Re-run once the API quota is restored to verify the live BM loop.")
    else:
        # /api/speak's wav flavor comes back headerless — convert the mp3 to a
        # plain 48k mono wav, the shape Chromium's fake-audio capture wants
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "48000", "-ac", "1",
             "-sample_fmt", "s16", wav], check=True)
        # the fake device loops the file forever — pad it with a 35s silent lead so
        # our speech lands AFTER Ahmad's opener (a clean user turn, not an
        # interruption the scheduler skips) and trail it with silence to close VAD
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af",
             "adelay=35000,apad=pad_dur=6", wav.replace(".wav", "-mic.wav")], check=True)
        wav = wav.replace(".wav", "-mic.wav")

        # fake mic: the TTS wav, played as if spoken into the microphone
        browser2 = p.chromium.launch(args=[
            "--autoplay-policy=no-user-gesture-required",
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream",
            f"--use-file-for-fake-audio-capture={wav}",
        ])
        live = browser2.new_page(viewport={"width": 1440, "height": 1000})
        live.goto(f"{BASE}/live.html?topic=3", wait_until="networkidle")  # pin Kesihatan — matches the speech
        live.click("#startBtn")
        ok(live.wait_for_selector("#clubBrief:not(.hidden)", timeout=30000) is not None,
           "C: club brief arrives on start")
        brief = live.evaluate("""() => ({
          q: document.getElementById('briefQuestion').textContent,
          agenda: document.querySelectorAll('#briefAgenda li').length,
          roster: document.querySelectorAll('#roster .speaker').length,
        })""")
        ok(len(brief["q"]) > 20, f"C: brief shows the Table Topic ({brief['q'][:50]!r})")
        ok(brief["agenda"] == 4 and brief["roster"] == 4,
           f"C: agenda + full roster rendered ({brief['agenda']} items, {brief['roster']} people)")
        live.wait_for_function("document.getElementById('statusText').textContent.startsWith('Live')", timeout=45000)
        ok(True, "C: meeting goes live")
        live.wait_for_timeout(62000)  # Ahmad's opener, then our one clean pass at ~35-55s
        live.click("#stopBtn")
        ok("report is on its way" in live.evaluate("() => document.getElementById('statusText').textContent"),
           "C: End button promises the meeting report")
        try:
            got = live.wait_for_selector("#meetingReport:not(.hidden)", timeout=30000) is not None
        except Exception:
            got = False
        ok(got, "C: End meeting -> the meeting report renders")
        if got:
            c1 = live.evaluate("""() => ({
              band: document.querySelector('#meetingReport .band-value').textContent,
              label: document.querySelector('#meetingReport .sub').textContent,
              rows: [...document.querySelectorAll('#meetingReport .report-table tr')]
                .filter(tr => { const td = tr.querySelector('td'); return td && !td.hasAttribute('colspan'); }).length,
              said: document.querySelector('.turn-cell') ? document.querySelector('.turn-cell').textContent : '',
              notes: document.querySelector('.notes-list').textContent.length > 40,
              pi: getComputedStyle(document.querySelectorAll('.pi-fill')[0]).width !== '0px',
            })""")
            ok(c1["band"] not in ("", "–"), f"C: real band estimate shown ({c1['band']!r})")
            ok("pass" in c1["label"], f"C: real pass count in the report ({c1['label']!r})")
            ok(c1["rows"] >= 1 and "saya" in c1["said"].lower(),
               f"C: our real Malay speech transcribed into the table ({c1['rows']} rows: {c1['said'][:60]!r})")
            ok(c1["notes"] and c1["pi"], "C: notes + Pengucapan/Kandungan rendered")
            live.screenshot(path=f"{SHOT}/meeting-report.png", full_page=True)
            h = live.evaluate("() => fetch('/api/history').then(r => r.json())")
            modes = [x["mode"] for x in h["attempts"][-8:]]
            ok("club" in modes, f"C: meeting passes persisted to history ({modes})")
        browser2.close()

    # ---------- D. deep links still route ----------
    pg.goto(f"{BASE}/?mode=practice", wait_until="networkidle")
    pg.wait_for_timeout(600)
    d1 = pg.evaluate("""() => ({
      sess: !document.getElementById('sessionView').classList.contains('hidden'),
      mode: typeof mode !== 'undefined' ? mode : null,
      q: document.getElementById('questionText').textContent.length > 10,
    })""")
    ok(d1["sess"] and d1["mode"] == "practice" and d1["q"],
       f"D: /?mode=practice deep-links into the drill (mode={d1['mode']})")

    ok(not [x for x in errs if not ("favicon" in x or "404" in x)],
       f"no console errors ({errs or 'none'})")
    ok(not bad404 or all("favicon" in u for u, _ in bad404), f"no real 404s ({bad404 or 'none'})")
    b.close()

print()
if FAILS:
    print(f"{len(FAILS)} FAILURES:"); [print(" -", x) for x in FAILS]; sys.exit(1)
print("ALL PASS")
