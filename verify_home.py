"""Verify the restructured home: destination + drills, baseline hint, focus-area coach."""
import sys
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
SHOT = "/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/a94c9853-38c7-4bcd-b794-49a72b4155bb/scratchpad"

FAILS = []
def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: FAILS.append(name)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    errs, bad404 = [], []
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad404.append((r.url, r.request.resource_type)) if r.status == 404 else None)
    pg.goto(f"{BASE}/", wait_until="networkidle")
    pg.wait_for_timeout(500)

    # ---------- A. structure (real history present) ----------
    a = pg.evaluate("""() => {
      const vis = el => el && !el.classList.contains('hidden');
      const featGrid = document.querySelector('[data-mode="muet_live"]').closest('.mode-grid');
      const drills = featGrid.nextElementSibling.id === 'progressCard'
        ? document.querySelectorAll('.mode-grid')[2] : null;
      const order = [...document.getElementById('homeView').children].map(c =>
        c.id || c.className.split(' ')[0]);
      const cards = drills ? [...drills.querySelectorAll('.mode-card')].map(c => c.dataset.mode) : [];
      const warm = document.querySelector('.mode-card.warmup');
      const sess = drills ? drills.querySelector('.mode-card[data-mode="session"]') : null;
      const focus = document.getElementById('homeFocus');
      return {
        sub: document.querySelector('.sub').textContent,
        onboardStep1Visible: vis(document.getElementById('onboardStep1')),
        onboardStep2Hidden: !vis(document.getElementById('onboardStep2')),
        featCards: featGrid.querySelectorAll('.mode-card').length,
        featIsLive: !!featGrid.querySelector('[data-mode="muet_live"]'),
        progressBetween: featGrid.nextElementSibling.id === 'progressCard'
          && document.querySelector('.drills-head').nextElementSibling === drills,
        drillsHead: document.querySelector('.drills-head').textContent.trim(),
        cards, order,
        warmW: warm ? Math.round(warm.getBoundingClientRect().width) : 0,
        sessW: sess ? Math.round(sess.getBoundingClientRect().width) : 0,
        progressVisible: vis(document.getElementById('progressCard')),
        hintHidden: document.getElementById('baselineHint').classList.contains('hidden'),
        focusText: focus.classList.contains('hidden') ? '(hidden)' : focus.textContent.trim(),
        realHistory: document.getElementById('progressMeta').textContent,
      };
    }""")
    ok("Drill the delivery" in a["sub"] and "The Podium" in a["sub"], "A: sub is the journey line")
    ok(a["onboardStep1Visible"] and a["onboardStep2Hidden"],
       "A: onboarding opens on step 1 (language), step 2 (goal) hidden until answered")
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
    m = b.new_page(viewport={"width": 450, "height": 900})
    m.goto(f"{BASE}/", wait_until="networkidle"); m.wait_for_timeout(400)
    m.screenshot(path=f"{SHOT}/home-journey-mobile.png", full_page=True)
    ok(m.evaluate("() => document.documentElement.scrollWidth <= 451"),
       "A: mobile no horizontal overflow")
    m.close()

    # ---------- A2. onboarding wizard: language, then goal, routes correctly ----------
    def onboard_flow(lang_btn, goal, expect_view, expect_mode=None):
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
        w.wait_for_timeout(400)
        result = w.evaluate(f"""() => ({{
          viewVisible: !document.getElementById('{expect_view}').classList.contains('hidden'),
          mode: typeof mode !== 'undefined' ? mode : null,
          lang: typeof currentLanguage !== 'undefined' ? currentLanguage : null,
        }})""")
        w.close()
        return step2, result

    step2, r = onboard_flow("onboardLangMs", "fillers", "sessionView")
    ok(step2["step1Hidden"] and step2["step2Visible"] and "Bahasa Malaysia" in step2["langLabel"],
       f"A2: picking a language advances to the goal step ({step2})")
    ok(r["viewVisible"] and r["mode"] == "practice" and r["lang"] == "ms",
       f"A2: BM + cut fillers -> practice, BM ({r})")

    _, r = onboard_flow("onboardLangMs", "structure", "sessionView")
    ok(r["viewVisible"] and r["mode"] == "bm_lisan" and r["lang"] == "ms",
       f"A2: BM + structure -> signposting drill ({r})")

    _, r = onboard_flow("onboardLangEn", "structure", "speechView")
    ok(r["viewVisible"], f"A2: English + structure -> learn from a world leader ({r})")

    _, r = onboard_flow("onboardLangEn", "interview", "sessionView")
    ok(r["viewVisible"] and r["mode"] == "session" and r["lang"] == "en",
       f"A2: English + interview -> mock interview, EN ({r})")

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

print()
if FAILS:
    print(f"{len(FAILS)} FAILURES:"); [print(" -", x) for x in FAILS]; sys.exit(1)
print("ALL PASS")
