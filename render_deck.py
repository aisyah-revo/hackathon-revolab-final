"""Render the Residuals deck to PDF + verification screenshots (1-based slide numbers)."""
import sys
from playwright.sync_api import sync_playwright

DECK = "file:///mnt/data/users/jupyter/hackathon-revolab-final/deck/deck.html"
OUT_PDF = "/mnt/data/users/jupyter/hackathon-revolab-final/deck/Revolites-Hackathon-Residuals-Deck.pdf"
SHOT_DIR = "/mnt/data/users/jupyter/hackathon-revolab-final/deck/assets"
SLIDES = [int(s) for s in sys.argv[1:]] or list(range(1, 11))  # default: every slide

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.goto(DECK)
    pg.wait_for_function("document.fonts.status === 'loaded'", timeout=15000)
    pg.wait_for_timeout(400)
    n = pg.locator(".slide").count()
    print(f"slides: {n}")
    # overflow check inside every slide
    over = pg.evaluate("""() => {
      const bad = [];
      document.querySelectorAll('.slide').forEach((s, i) => {
        const r = s.getBoundingClientRect();
        s.querySelectorAll('*').forEach(el => {
          const e = el.getBoundingClientRect();
          if (e.bottom > r.bottom + 1 || e.right > r.right + 1)
            bad.push(`slide ${i+1}: ${el.className || el.tagName} overflows`);
        });
      });
      return bad.slice(0, 10);
    }""")
    print("overflow:", over or "none")
    for i in SLIDES:
        pg.locator(".slide").nth(i - 1).screenshot(path=f"{SHOT_DIR}/deck-slide-{i}.png")
        print(f"shot slide {i}")
    pg.pdf(path=OUT_PDF, prefer_css_page_size=True, print_background=True)
    print("pdf written")
    b.close()
