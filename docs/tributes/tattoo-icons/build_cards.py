#!/usr/bin/env python3
"""Render the Tattoo Icons tribute card sheet and four single cards.

Outputs:
  Tattoo_Icons_Tribute_Cards.pdf / .png   (Letter sheet, four 3.5 x 5 in cards)
  Tattoo_Icons_Card_1.pdf / .png ... _4  (single 3.5 x 5 in cards)
"""
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
HTML = HERE / "Tattoo_Icons_Tribute_Cards.html"
SHEET_PDF = HERE / "Tattoo_Icons_Tribute_Cards.pdf"
SHEET_PNG = HERE / "Tattoo_Icons_Tribute_Cards.png"


def render_sheet(page):
    page.goto(HTML.as_uri())
    page.wait_for_timeout(1200)
    page.pdf(
        path=str(SHEET_PDF),
        format="Letter",
        print_background=True,
        margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
    )
    page.screenshot(path=str(SHEET_PNG), full_page=False)


def render_single(page, n):
    page.goto(HTML.as_uri())
    page.wait_for_timeout(800)
    page.add_style_tag(
        content=f"""
        @page {{ size: 3.5in 5in; margin: 0; }}
        @media print {{
          html, body {{ width: 3.5in !important; height: 5in !important; }}
          body {{ background: #f2ead8 !important; }}
          .sheet {{
            width: 3.5in !important;
            height: 5in !important;
            padding: 0 !important;
            gap: 0 !important;
            display: block !important;
          }}
          .card {{ display: none !important; }}
          .card:nth-of-type({n}) {{ display: block !important; }}
        }}
        """
    )
    pdf = HERE / f"Tattoo_Icons_Card_{n}.pdf"
    page.pdf(
        path=str(pdf),
        width="3.5in",
        height="5in",
        print_background=True,
        margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
    )
    return pdf


def pdftoppm(pdf, prefix, dpi):
    subprocess.run(
        ["pdftoppm", "-png", "-r", str(dpi), "-singlefile", str(pdf), str(prefix)],
        check=True,
    )


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/chromium", args=["--no-sandbox"]
        )
        page = browser.new_page(
            viewport={"width": 816, "height": 1056}, device_scale_factor=2
        )
        render_sheet(page)
        singles = [render_single(page, n) for n in range(1, 5)]
        browser.close()

    pdftoppm(SHEET_PDF, SHEET_PNG.with_suffix(""), 200)
    for n, pdf in enumerate(singles, 1):
        pdftoppm(pdf, HERE / f"Tattoo_Icons_Card_{n}", 300)

    print("sheet:", SHEET_PDF.name, SHEET_PDF.stat().st_size, "bytes")
    for n in range(1, 5):
        print(
            f"card {n}:",
            (HERE / f"Tattoo_Icons_Card_{n}.pdf").name,
            (HERE / f"Tattoo_Icons_Card_{n}.pdf").stat().st_size,
            "bytes",
        )


if __name__ == "__main__":
    main()
