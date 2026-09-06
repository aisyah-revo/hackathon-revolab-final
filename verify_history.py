"""Screenshot home with seeded history + run a real TTS->STT practice round."""
from playwright.sync_api import sync_playwright

SHOT = "/mnt/data/tmp/claude-1003/-mnt-data-users-jupyter-hackathon-revolab-final/a94c9853-38c7-4bcd-b794-49a72b4155bb/scratchpad/home-with-history.png"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto("http://localhost:8123/", wait_until="networkidle")
    pg.click("#onboardSkip")
    pg.wait_for_timeout(300)
    card = pg.locator("#progressCard")
    print("progressCard visible:", card.is_visible())
    if card.is_visible():
        pg.locator("#progressCard").scroll_into_view_if_needed()
        pg.wait_for_timeout(300)
        card.screenshot(path=SHOT)
        print("shot saved")
        print("band shown:", pg.locator("#bandNow").inner_text())
        print("meta:", pg.locator("#progressMeta").inner_text())
    print("console errors:", errs or "none")
    b.close()
