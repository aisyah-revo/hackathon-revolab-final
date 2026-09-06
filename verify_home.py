"""Verify the front door (onboarding) and the restructured home: destination
+ drills, baseline hint, focus-area coach."""
import sys
from playwright.sync_api import sync_playwright

from app.history import record_attempt, DB_PATH
import sqlite3

BASE = "http://localhost:8123"
SHOT = "/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/a94c9853-38c7-4bcd-b794-49a72b4155bb/scratchpad"

FAILS = []
def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: FAILS.append(name)

# Section A exercises the "real history already exists" state — seed it
# ourselves rather than relying on whatever the demo DB happens to hold, and
# wipe it back to empty afterward so the shared demo DB stays pristine.
for _ in range(3):
    record_attempt(mode="practice", language="en", question="seed", wpm=130,
                    filler_count=3, clarity_pct=90, pause_count=0,
                    content_score=75, score=78, detected_language="en")

with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    errs, bad404 = [], []
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad404.append((r.url, r.request.resource_type)) if r.status == 404 else None)
    pg.goto(f"{BASE}/", wait_until="networkidle")
    pg.wait_for_timeout(500)

    # ---------- A0. onboarding is the front door — shown first, by default ----------
    a0 = pg.evaluate("""() => {
      const vis = el => el && !el.classList.contains('hidden');
      return {
        onboardVisible: vis(document.getElementById('onboardView')),
        homeHidden: !vis(document.getElementById('homeView')),
        sub: document.querySelector('.sub').textContent,
        step1Visible: vis(document.getElementById('onboardStep1')),
        step2Hidden: !vis(document.getElementById('onboardStep2')),
      };
    }""")
    ok(a0["onboardVisible"] and a0["homeHidden"], "A0: a brand-new visit shows onboarding, not home")
    ok("Two quick questions" in a0["sub"], f"A0: onboarding intro is the first thing on the page ({a0['sub']!r})")
    ok(a0["step1Visible"] and a0["step2Hidden"],
       "A0: onboarding opens on step 1 (language), step 2 (goal) hidden until answered")
    pg.screenshot(path=f"{SHOT}/onboard-front-door.png", full_page=True)

    m = b.new_page(viewport={"width": 450, "height": 900})
    m.goto(f"{BASE}/", wait_until="networkidle"); m.wait_for_timeout(400)
    m.screenshot(path=f"{SHOT}/onboard-front-door-mobile.png", full_page=True)
    ok(m.evaluate("() => document.documentElement.scrollWidth <= 451"),
       "A0: onboarding fits mobile width, no horizontal overflow")
    m.close()

    # skip past onboarding on the main page — the rest of section A exercises home
    pg.click("#onboardSkip")
    pg.wait_for_timeout(400)

    # ---------- A. structure (real history present) ----------
    a = pg.evaluate("""() => {
      const vis = el => el && !el.classList.contains('hidden');
      const featGrid = document.querySelector('[data-mode="muet_live"]').closest('.mode-grid');
      const drills = featGrid.nextElementSibling.id === 'progressCard'
        ? document.querySelectorAll('.mode-grid')[2] : null;
      const cards = drills ? [...drills.querySelectorAll('.mode-card')].map(c => c.dataset.mode) : [];
      const warm = document.querySelector('.mode-card.warmup');
      const sess = drills ? drills.querySelector('.mode-card[data-mode="session"]') : null;
      const focus = document.getElementById('homeFocus');
      return {
        onboardHidden: !vis(document.getElementById('onboardView')),
        homeVisible: vis(document.getElementById('homeView')),
        sub: document.querySelector('#homeView .sub').textContent,
        featCards: featGrid.querySelectorAll('.mode-card').length,
        featIsLive: !!featGrid.querySelector('[data-mode="muet_live"]'),
        progressBetween: featGrid.nextElementSibling.id === 'progressCard'
          && !!(document.querySelector('.drills-head').compareDocumentPosition(drills)
                & Node.DOCUMENT_POSITION_FOLLOWING),
        drillsHead: document.querySelector('.drills-head').textContent.trim(),
        cards,
        warmW: warm ? Math.round(warm.getBoundingClientRect().width) : 0,
        sessW: sess ? Math.round(sess.getBoundingClientRect().width) : 0,
        progressVisible: vis(document.getElementById('progressCard')),
        hintHidden: document.getElementById('baselineHint').classList.contains('hidden'),
        focusText: focus.classList.contains('hidden') ? '(hidden)' : focus.textContent.trim(),
        realHistory: document.getElementById('progressMeta').textContent,
      };
    }""")
    ok(a["onboardHidden"] and a["homeVisible"], "A: skipping onboarding lands on home")
    ok("Drill the delivery" in a["sub"] and "The Podium" in a["sub"], "A: sub is the journey line")
    ok(a["featCards"] == 1 and a["featIsLive"], "A: featured grid = The Podium room alone")
    ok(a["progressBetween"], "A: progress card sits between room and drills")
    ok("Build what the room measures" in a["drillsHead"], "A: drills section labelled")
    ok(a["cards"] == ["session", "bm_lisan", "practice", "speech_analysis"],
       f"A: drills order {a['cards']}")
    ok(a["warmW"] > a["sessW"] * 2, f"A: warm-up + speech-analysis span full rows ({a['warmW']} vs {a['sessW']})")
    ok(a["progressVisible"] and a["hintHidden"], "A: real history -> card shown, hint hidden")
    ok(a["focusText"] == "(hidden)" or a["focusText"].startswith("Focus area:"),
       f"A: focus row consistent with real data ({a['focusText']!r}; {a['realHistory']})")
    pg.screenshot(path=f"{SHOT}/home-journey.png", full_page=True)

    # ---------- A1. returning visitor / deep link both bypass onboarding ----------
    r1 = b.new_page(viewport={"width": 1440, "height": 1000})
    r1.goto(f"{BASE}/", wait_until="networkidle")
    r1.evaluate("localStorage.setItem('residuals_onboarded','1')")
    r1.goto(f"{BASE}/", wait_until="networkidle"); r1.wait_for_timeout(300)
    onb = r1.evaluate("""() => ({
      onboardHidden: document.getElementById('onboardView').classList.contains('hidden'),
      homeVisible: !document.getElementById('homeView').classList.contains('hidden'),
    })""")
    ok(onb["onboardHidden"] and onb["homeVisible"], "A1: a returning visitor (localStorage flag) skips straight to home")
    r1.close()

    r2 = b.new_page(viewport={"width": 1440, "height": 1000})
    r2.goto(f"{BASE}/?mode=practice", wait_until="networkidle"); r2.wait_for_timeout(300)
    dl = r2.evaluate("""() => ({
      onboardHidden: document.getElementById('onboardView').classList.contains('hidden'),
      sessVisible: !document.getElementById('sessionView').classList.contains('hidden'),
    })""")
    ok(dl["onboardHidden"] and dl["sessVisible"], "A1: a deep link (?mode=practice) bypasses onboarding entirely")
    r2.close()

    # ---------- A2. onboarding wizard: language, then goal, recommends on home ----------
    def onboard_flow(lang_btn, goal):
        w = b.new_page(viewport={"width": 1440, "height": 1000})
        w.goto(f"{BASE}/", wait_until="networkidle")
        w.click(f"#{lang_btn}")
        w.wait_for_timeout(200)
        step2 = w.evaluate("""() => ({
          step1Hidden: document.getElementById('onboardStep1').classList.contains('hidden'),
          step2Visible: !document.getElementById('onboardStep2').classList.contains('hidden'),
          langLabel: document.getElementById('onboardLangLabel').textContent,
        })""")
        w.click(f'#onboardGoals .mode-card[data-goal="{goal}"]')
        w.wait_for_timeout(500)
        result = w.evaluate("""() => {
          const rec = document.querySelector('#drillsGrid .mode-card.recommended');
          return {
            onboardHidden: document.getElementById('onboardView').classList.contains('hidden'),
            homeVisible: !document.getElementById('homeView').classList.contains('hidden'),
            recommendedMode: rec ? rec.dataset.mode : null,
            onboarded: localStorage.getItem('residuals_onboarded'),
            lang: typeof currentLanguage !== 'undefined' ? currentLanguage : null,
          };
        }""")
        w.close()
        return step2, result

    step2, r = onboard_flow("onboardLangMs", "fillers")
    ok(step2["step1Hidden"] and step2["step2Visible"] and "Bahasa Malaysia" in step2["langLabel"],
       f"A2: picking a language advances to the goal step ({step2})")
    ok(r["onboardHidden"] and r["homeVisible"] and r["recommendedMode"] == "practice"
       and r["lang"] == "ms" and r["onboarded"] == "1",
       f"A2: BM + cut fillers -> home, practice recommended, BM ({r})")

    _, r = onboard_flow("onboardLangMs", "structure")
    ok(r["homeVisible"] and r["recommendedMode"] == "bm_lisan" and r["lang"] == "ms",
       f"A2: BM + structure -> home, signposting drill recommended ({r})")

    _, r = onboard_flow("onboardLangEn", "structure")
    ok(r["homeVisible"] and r["recommendedMode"] == "speech_analysis" and r["lang"] == "en",
       f"A2: English + structure -> home, learn-from-a-world-leader recommended ({r})")

    _, r = onboard_flow("onboardLangEn", "interview")
    ok(r["homeVisible"] and r["recommendedMode"] == "session" and r["lang"] == "en",
       f"A2: English + interview -> home, mock interview recommended ({r})")

    # ---------- B. empty history -> baseline hint, no card ----------
    e = pg.evaluate("""() => {
      renderProgress({total: 0, attempts: [], avg_score: 0, delta: 0, band: '-'});
      return {
        hint: !document.getElementById('baselineHint').classList.contains('hidden'),
        card: !document.getElementById('progressCard').classList.contains('hidden'),
        focus: document.getElementById('homeFocus').classList.contains('hidden'),
      };
    }""")
    ok(e["hint"] and not e["card"] and e["focus"], "B: empty history -> hint shown, card + focus hidden")

    # ---------- C. focus-area math + one-tap drill ----------
    c1 = pg.evaluate("""() => {
      const mk = (wpm, f, cl, pa, co) => ({ts: new Date().toISOString(), wpm, filler_count: f,
        clarity_pct: cl, pause_count: pa, content_score: co, score: 70});
      const attempts = [mk(130,8,90,0,80), mk(135,7,91,0,82), mk(128,9,89,1,78)];
      renderProgress({total: 6, avg_score: 70, delta: 2, band: 'B1', attempts});
      const hf = document.getElementById('homeFocus');
      return {hidden: hf.classList.contains('hidden'), text: hf.textContent.trim(),
               hasBtn: !!document.getElementById('focusDrillBtn')};
    }""")
    ok(not c1["hidden"] and "filler words" in c1["text"] and c1["hasBtn"],
       f"C: weakest=fillers -> focus row + drill button ({c1['text']!r})")
    pg.click("#focusDrillBtn"); pg.wait_for_timeout(700)
    c1b = pg.evaluate("""() => ({
      sess: !document.getElementById('sessionView').classList.contains('hidden'),
      mode, dots: document.getElementById('progressRow').textContent,
      q: document.getElementById('questionText').textContent.length > 10,
    })""")
    ok(c1b["sess"] and c1b["mode"] == "practice" and c1b["q"] and c1b["dots"] == "",
       f"C: drill button opens free practice (mode={c1b['mode']}, q={c1b['q']})")

    c2 = pg.evaluate("""() => {
      const mk = (wpm, f, cl, pa, co) => ({ts: new Date().toISOString(), wpm, filler_count: f,
        clarity_pct: cl, pause_count: pa, content_score: co, score: 70});
      const attempts = [mk(130,0,95,0,90), mk(135,1,94,0,91), mk(125,0,96,0,92)];
      renderProgress({total: 3, avg_score: 91, delta: 4, band: 'B2', attempts});
      return document.getElementById('homeFocus').classList.contains('hidden');
    }""")
    ok(c2, "C: all skills >=85 -> focus row hidden")

    # ---------- D. home refresh + baseline button ----------
    pg.click("#backHome"); pg.wait_for_timeout(600)
    d2 = pg.evaluate("""() => ({
      home: !document.getElementById('homeView').classList.contains('hidden'),
      card: !document.getElementById('progressCard').classList.contains('hidden'),
      meta: document.getElementById('progressMeta').textContent,
    })""")
    ok(d2["home"] and d2["card"] and "answers so far" in d2["meta"],
       f"D: back home re-fetches history (progress '{d2['meta']}')")
    pg.evaluate("renderProgress({total:0, attempts:[]})")
    pg.click("#baselineBtn"); pg.wait_for_timeout(600)
    d1 = pg.evaluate("""() => ({
      sess: !document.getElementById('sessionView').classList.contains('hidden'),
      mode, nextShown: !document.getElementById('nextBtn').classList.contains('hidden'),
    })""")
    ok(d1["sess"] and d1["mode"] == "practice" and d1["nextShown"],
       "D: baseline hint button -> free practice with New-question visible")

    ok(not [x for x in errs if not ("favicon" in x or "404" in x)],
       f"no console errors ({errs or 'none'})")
    ok(not bad404 or all("favicon" in u for u, _ in bad404), f"no real 404s ({bad404 or 'none'})")
    b.close()

# Restore the demo DB to empty — we only seeded history for section A.
with sqlite3.connect(DB_PATH) as _c:
    _c.execute("DELETE FROM attempts")

print()
if FAILS:
    print(f"{len(FAILS)} FAILURES:"); [print(" -", x) for x in FAILS]; sys.exit(1)
print("ALL PASS")
