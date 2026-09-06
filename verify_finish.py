"""Batched verify of the 5 finish-review fixes: computed styles + screenshots."""
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
SHOT = "/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/a94c9853-38c7-4bcd-b794-49a72b4155bb/scratchpad"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

    # --- home: masthead, mode cards with redrawn icons ---
    pg.goto(f"{BASE}/", wait_until="networkidle")
    pg.click("#onboardSkip")
    pg.wait_for_timeout(500)
    pg.screenshot(path=f"{SHOT}/finish-home.png")
    print("icon svgs on home:", pg.locator("[data-icon] svg").count())

    # --- session view: static ring, serif section titles, chip contrast ---
    pg.locator('#drillsGrid .mode-card[data-mode="practice"]').click()
    pg.wait_for_timeout(800)  # question loads
    pg.screenshot(path=f"{SHOT}/finish-stage.png")
    checks = pg.evaluate("""() => {
      const cs = (sel, prop) => {
        const el = document.querySelector(sel);
        return el ? getComputedStyle(el)[prop] : 'MISSING';
      };
      const tmp = document.createElement('span');
      tmp.className = 'chip medium'; tmp.textContent = 'x';
      document.body.appendChild(tmp);
      const chipColor = getComputedStyle(tmp).color;
      tmp.remove();
      return {
        ringAnim: cs('.orb-ring', 'animationName'),
        ringBg: cs('.orb-ring', 'backgroundColor'),
        micAnim: cs('.mic-btn', 'animationName'),
        titleFont: cs('.section-title', 'fontFamily'),
        titleTransform: cs('.section-title', 'textTransform'),
        chipMediumColor: chipColor,
        keyframeSpin: [...document.styleSheets].some(s => { try {
          return [...s.cssRules].some(r => r.name === 'spin' || r.name === 'float');
        } catch(e) { return false; } }),
      };
    }""")
    for k, v in checks.items():
        print(f"{k}: {v}")

    # --- live room: calmed stage ---
    pg2 = b.new_page(viewport={"width": 1440, "height": 1000})
    pg2.on("console", lambda m: errs.append("live: " + m.text) if m.type == "error" else None)
    pg2.goto(f"{BASE}/live.html", wait_until="networkidle")
    pg2.wait_for_timeout(500)
    live = pg2.evaluate("""() => {
      const cs = (sel, prop) => { const el = document.querySelector(sel);
        return el ? getComputedStyle(el)[prop] : 'MISSING'; };
      return { ringAnim: cs('.orb-ring', 'animationName'), ringBg: cs('.orb-ring', 'backgroundColor'),
               faceAnim: cs('.orb-face', 'animationName') };
    }""")
    for k, v in live.items():
        print(f"live {k}: {v}")
    pg2.locator("#orbWrap").scroll_into_view_if_needed()
    pg2.wait_for_timeout(300)
    pg2.screenshot(path=f"{SHOT}/finish-live.png")

    print("console errors:", errs or "none")
    b.close()
