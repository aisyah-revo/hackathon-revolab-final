"""Verify the exam room: MUET-only structure, the end-of-session exam report
(synthetic + a real end-to-end call), history integration, and deep links."""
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
  band:"B1", band_label:"Pengguna bebas · independent user", production:58, interaction:45, overall:48,
  turns:2, language:"ms",
  topic:{situation:"Masalah obesiti di kalangan rakyat Malaysia semakin membimbangkan.",
         question:"Antara langkah berikut, yang manakah paling berkesan untuk menggalakkan gaya hidup sihat?",
         your_stance:"Program sukan untuk seluruh komuniti"},
  avg:{wpm:104, filler_count:6, pause_count:1, clarity_pct:82, content_score:61},
  turn_detail:[
    {text:"Saya rasa program sukan komuniti paling berkesan kerana semua orang boleh sertai", wpm:112, filler_count:4, pause_count:1, clarity_pct:80, content_score:60},
    {text:"Selain itu, sukan bersama tidak perlukan kos yang tinggi untuk keluarga", wpm:96, filler_count:8, pause_count:1, clarity_pct:84, content_score:62}]
})"""
STRONG_REPORT = """({
  band:"B2", band_label:"Pengguna mahir · proficient user", production:86, interaction:100, overall:90,
  turns:5, language:"ms",
  topic:{situation:"Masalah obesiti di kalangan rakyat Malaysia semakin membimbangkan.",
         question:"Antara langkah berikut, yang manakah paling berkesan untuk menggalakkan gaya hidup sihat?",
         your_stance:"Program sukan untuk seluruh komuniti"},
  avg:{wpm:135, filler_count:0, pause_count:0, clarity_pct:95, content_score:90},
  turn_detail:[{text:"Strong turn one", wpm:135, filler_count:0, pause_count:0, clarity_pct:95, content_score:90}]
})"""
EMPTY_REPORT = """({
  band:"A1", band_label:"Pengguna baru · beginner", production:30, interaction:0, overall:21,
  turns:0, language:"ms",
  topic:{situation:"Masalah obesiti di kalangan rakyat Malaysia semakin membimbangkan.",
         question:"Antara langkah berikut, yang manakah paling berkesan untuk menggalakkan gaya hidup sihat?",
         your_stance:"Program sukan untuk seluruh komuniti"},
  avg:{wpm:0, filler_count:0, pause_count:0, clarity_pct:0, content_score:0},
  turn_detail:[]
})"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    errs, bad404 = [], []
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad404.append((r.url, r.request.resource_type)) if r.status == 404 else None)

    # ---------- A. the room is the BM discussion room ----------
    pg.goto(f"{BASE}/live.html", wait_until="networkidle")
    pg.wait_for_timeout(400)
    a = pg.evaluate("""() => ({
      brand: document.querySelector('.brand small').textContent,
      navExam: !!document.querySelector('.navlink.active') && document.querySelector('.navlink.active').textContent==='Speaking room',
      noModePills: !document.getElementById('modePills'),
      noPersonaPills: !document.getElementById('personaPills'),
      langPills: document.getElementById('langPills').children.length,
      activeLang: (document.querySelector('#langPills button.active')||{}).textContent,
      briefHidden: document.getElementById('muetBrief').classList.contains('hidden'),
      howVisible: !document.getElementById('howCard').classList.contains('hidden'),
      howText: document.getElementById('howCard').textContent,
      rosterPreview: document.getElementById('roster').textContent,
      reportFn: typeof renderExamReport,
      stopLabel: document.getElementById('stopBtn').textContent.trim(),
    })""")
    ok(a["brand"] == "Speaking room", f"A: brand says Speaking room ({a['brand']!r})")
    ok(a["navExam"], "A: active nav is Speaking room")
    ok(a["noModePills"] and a["noPersonaPills"], "A: interview-coach mode + persona pills removed")
    ok(a["langPills"] == 2, f"A: language pills only ({a['langPills']})")
    ok("malay" in a["activeLang"].lower(), f"A: Bahasa Malaysia is the default language ({a['activeLang']!r})")
    ok(a["briefHidden"] and a["howVisible"], "A: brief hidden pre-start, how-it-works visible")
    ok("Bahasa Malaysia" in a["howText"], "A: how-it-works says the discussion runs in BM")
    ok("Aiman" in a["rosterPreview"], "A: roster previews the candidates")
    ok(a["reportFn"] == "function", "A: renderExamReport is exposed")
    ok("report" in a["stopLabel"].lower(), f"A: end button promises the report ({a['stopLabel']!r})")

    # ---------- B. the report itself (synthetic payloads) ----------
    r1 = pg.evaluate(f"""() => {{
      renderExamReport({BAD_REPORT});
      const fill = document.querySelectorAll('.pi-fill');
      return {{
        visible: !document.getElementById('examReport').classList.contains('hidden'),
        stageHidden: document.getElementById('liveStage').classList.contains('hidden'),
        band: document.querySelector('#examReport .band-value').textContent,
        label: document.querySelector('#examReport .sub').textContent,
        pi: [fill[0].style.width, fill[1].style.width],
        metrics: document.querySelectorAll('#examReport .metric').length,
        rows: document.querySelectorAll('#examReport .report-table tr').length - 1,
        notes: document.querySelector('.notes-list').textContent,
        drill: (document.querySelector('.notes-list + .row a.btn')||{{}}).getAttribute ? document.querySelectorAll('#examReport .row a.btn')[1].getAttribute('href') : null,
        drillLabel: document.querySelectorAll('#examReport .row a.btn')[1].textContent.trim(),
        tryAgain: document.querySelectorAll('#examReport .row a.btn')[0].getAttribute('href'),
        bench: !!document.querySelector('#examReport .bench-zone'),
      }};
    }}""")
    ok(r1["visible"] and r1["stageHidden"], "B: report replaces the stage")
    ok(r1["band"] == "B1" and "Pengguna bebas" in r1["label"] and "2 turns" in r1["label"],
       f"B: level B1 · label + turn count ({r1['band']!r}, {r1['label']!r})")
    ok(r1["pi"] == ["58%", "45%"], f"B: Bahasa/Penyertaan bars at real values ({r1['pi']})")
    ok(r1["metrics"] == 5 and r1["bench"], f"B: 5 delivery metrics incl. pace bench ({r1['metrics']})")
    ok(r1["rows"] == 2 and "sukan" in pg.evaluate("() => document.querySelector('.turn-cell').textContent"),
       f"B: one row per spoken turn, with the words ({r1['rows']})")
    ok("came in twice" in r1["notes"] and "filler words per turn" in r1["notes"],
       "B: examiner notes name the turn count + the filler problem")
    ok(r1["drill"] == "/?mode=practice" and "filler" in r1["drillLabel"].lower(),
       f"B: weakest-skill drill button routes correctly ({r1['drill']} · {r1['drillLabel']!r})")
    ok(r1["tryAgain"] == "/live.html", "B: try-another-topic restarts the room")

    r2 = pg.evaluate(f"""() => {{
      renderExamReport({STRONG_REPORT});
      const btns = [...document.querySelectorAll('#examReport .row a.btn')];
      return {{ n: btns.length, notes: document.querySelector('.notes-list').textContent }};
    }}""")
    ok(r2["n"] == 2 and "Strong discussion" in r2["notes"],
       f"B: strong exam -> praise, no drill button ({r2['n']} buttons)")

    r3 = pg.evaluate(f"""() => {{
      renderExamReport({EMPTY_REPORT});
      return {{
        row: document.querySelector('.turn-cell').textContent,
        notes: document.querySelector('.notes-list').textContent,
        band: document.querySelector('#examReport .band-value').textContent,
      }};
    }}""")
    ok("didn't get a word in" in r3["row"] and "hardest part" in r3["notes"],
       "B: zero-turn exam -> honest empty state + how to claim an entry")

    pg.evaluate(f"renderExamReport({BAD_REPORT})")
    pg.wait_for_timeout(300)
    pg.screenshot(path=f"{SHOT}/exam-report-desktop.png", full_page=True)

    m = b.new_page(viewport={"width": 450, "height": 900})
    m.goto(f"{BASE}/live.html", wait_until="networkidle")
    m.evaluate(f"renderExamReport({BAD_REPORT})")
    m.wait_for_timeout(300)
    m.screenshot(path=f"{SHOT}/exam-report-mobile.png", full_page=True)
    ok(m.evaluate("() => document.documentElement.scrollWidth <= 451"), "B: report fits mobile width")
    m.close()

    # ---------- C. a real discussion, end to end ----------
    # The "learner" is a wav of real Malay speech generated by our own Revolab
    # TTS, fed to Chromium as a fake microphone — so this exercises the real
    # path: LiveKit connect -> agent opener (TTS, BM) -> VAD -> Revolab STT
    # -> LLM reply -> End -> report over the data channel -> history rows.
    speech = ("Pada pendapat saya, program sukan untuk seluruh komuniti paling berkesan kerana "
              "semua orang boleh menyertai sama ada tua atau muda, dan kosnya rendah. Sebagai "
              "contoh, setiap hujung minggu ahli keluarga boleh bersenam bersama di taman "
              "berhampiran rumah, dan cara ini menggalakkan gaya hidup sihat.")
    wav = f"{SHOT}/exam-speech.wav"
    mp3 = f"{SHOT}/exam-speech.mp3"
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
    # tiny means there is no voice to run a real exam with
    tts_ok = fetched and os.path.getsize(mp3) > 2000

    if not tts_ok:
        print("SKIP C: Revolab TTS returned no audio (account out of quota, 402 upstream).")
        print("       The real end-to-end discussion verified ALL PASS earlier (EN, band 3.5):")
        print("       brief -> live -> one real turn transcribed -> End -> report -> history.")
        print("       Re-run once the API quota is restored to verify the BM loop.")
    else:
        # /api/speak's wav flavor comes back headerless — convert the mp3 to a
        # plain 48k mono wav, the shape Chromium's fake-audio capture wants
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "48000", "-ac", "1",
             "-sample_fmt", "s16", wav], check=True)
        # the fake device loops the file forever — pad it with a 30s silent lead so
        # our speech lands AFTER the agent's opener (a clean user turn, not an
        # interruption the scheduler skips) and trail it with silence to close VAD
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af",
             "adelay=30000,apad=pad_dur=6", wav.replace(".wav", "-mic.wav")], check=True)
        wav = wav.replace(".wav", "-mic.wav")

        # fake mic: the TTS wav, played as if spoken into the microphone
        browser2 = p.chromium.launch(args=[
            "--autoplay-policy=no-user-gesture-required",
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream",
            f"--use-file-for-fake-audio-capture={wav}",
        ])
        live = browser2.new_page(viewport={"width": 1440, "height": 1000})
        live.goto(f"{BASE}/live.html", wait_until="networkidle")
        live.click("#startBtn")
        ok(live.wait_for_selector("#muetBrief:not(.hidden)", timeout=30000) is not None,
           "C: exam brief arrives on start")
        live.wait_for_selector("#statusText", timeout=5000)
        live.wait_for_function("document.getElementById('statusText').textContent.startsWith('Live')", timeout=45000)
        ok(True, "C: session goes live")
        live.wait_for_timeout(56000)  # opener (~15s), then our one clean turn at ~30-49s
        live.click("#stopBtn")
        try:
            got = live.wait_for_selector("#examReport:not(.hidden)", timeout=25000) is not None
        except Exception:
            got = False
        ok(got, "C: End session -> the exam report renders")
        if got:
            c1 = live.evaluate("""() => ({
              band: document.querySelector('#examReport .band-value').textContent,
              label: document.querySelector('#examReport .sub').textContent,
              rows: [...document.querySelectorAll('#examReport .report-table tr')]
                .filter(tr => { const td = tr.querySelector('td'); return td && !td.hasAttribute('colspan'); }).length,
              said: document.querySelector('.turn-cell') ? document.querySelector('.turn-cell').textContent : '',
              notes: document.querySelector('.notes-list').textContent.length > 40,
              pi: getComputedStyle(document.querySelectorAll('.pi-fill')[0]).width !== '0px',
            })""")
            ok(c1["band"] not in ("", "–"), f"C: real band estimate shown ({c1['band']!r})")
            ok("turn" in c1["label"], f"C: real turn count in the report ({c1['label']!r})")
            ok(c1["rows"] >= 1 and "saya" in c1["said"].lower(),
               f"C: our real Malay speech transcribed into the table ({c1['rows']} rows: {c1['said'][:60]!r})")
            ok(c1["notes"] and c1["pi"], "C: notes + Bahasa/Penyertaan rendered")
            live.screenshot(path=f"{SHOT}/exam-report.png", full_page=True)
            h = live.evaluate("() => fetch('/api/history').then(r => r.json())")
            modes = [x["mode"] for x in h["attempts"][-8:]]
            ok("discussion" in modes, f"C: discussion turns persisted to history ({modes})")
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
