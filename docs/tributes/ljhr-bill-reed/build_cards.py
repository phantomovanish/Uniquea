#!/usr/bin/env python3
"""Render the four LJHR Bill Reed tribute cards to a Letter sheet and previews."""

from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent
HTML = OUT / "LJHR_Bill_Reed_Tribute_Cards.html"
SINGLE_HTML = OUT / "LJHR_Bill_Reed_Tribute_Card_1.html"
PDF = OUT / "LJHR_Bill_Reed_Tribute_Cards.pdf"
SINGLE_PDF = OUT / "LJHR_Bill_Reed_Tribute_Card_1.pdf"
SHEET_PNG = OUT / "LJHR_Bill_Reed_Tribute_Cards.png"
CARD_PNG = OUT / "LJHR_Bill_Reed_Tribute_Card_1.png"

SINGLE_STYLE = """
<style id="single-card-page">
  @page { size: 3.5in 5in; margin: 0; }
  html, body { width: 3.5in; height: 5in; background: #e9e1d2; }
  .sheet { width: 3.5in; height: 5in; padding: 0; display: block; gap: 0; }
  .card { width: 3.5in; height: 5in; border: none; }
  .card:not(:first-child) { display: none; }
</style>
"""


def main():
    html = HTML.read_text()
    single_html = html.replace("</head>", SINGLE_STYLE + "</head>")
    SINGLE_HTML.write_text(single_html)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 816, "height": 1056}, device_scale_factor=3)
        page.goto(HTML.as_uri())
        page.wait_for_timeout(900)
        page.pdf(path=str(PDF), format="Letter", print_background=True,
                 margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        page.screenshot(path=str(SHEET_PNG), full_page=False)
        page.locator(".card").first.screenshot(path=str(CARD_PNG))

        single_page = browser.new_page(viewport={"width": 336, "height": 480}, device_scale_factor=3)
        single_page.goto(SINGLE_HTML.as_uri())
        single_page.wait_for_timeout(900)
        single_page.pdf(path=str(SINGLE_PDF), prefer_css_page_size=True,
                        print_background=True,
                        margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        browser.close()
    print("pdf", PDF.stat().st_size)
    print("single_pdf", SINGLE_PDF.stat().st_size)
    print("sheet_png", SHEET_PNG.stat().st_size)
    print("card_png", CARD_PNG.stat().st_size)


if __name__ == "__main__":
    main()
