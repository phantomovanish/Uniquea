#!/usr/bin/env python3
"""Build a QR card that opens the public Uniquea archive, not a landing page."""

from pathlib import Path
import qrcode
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent
URL = "https://github.com/phantomovanish/Uniquea"
INK = "#15202b"
TEAL = "#0f6b66"
PAPER = "#f7f5ef"
LINE = "#d9d4c7"
MUTED = "#5b6570"

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
SERIF = FONT_DIR / "DejaVuSerif.ttf"
SANS = FONT_DIR / "DejaVuSans.ttf"
SANS_B = FONT_DIR / "DejaVuSans-Bold.ttf"
MONO = FONT_DIR / "DejaVuSansMono.ttf"


def qr_image(box_size: int) -> Image.Image:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=box_size,
        border=4,
    )
    qr.add_data(URL)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def wrap(draw, text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for word in words:
        test = f"{cur} {word}".strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def build_clean():
    img = qr_image(18)  # 37 modules + 8 border = 45; 45 * 18 = 810
    img.save(OUT / "Uniquea_Public_Archive_QR_clean.png")
    print("clean", img.size)


def build_poster():
    W, H = 1400, 1800
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    kicker = ImageFont.truetype(str(SANS_B), 24)
    title = ImageFont.truetype(str(SERIF), 118)
    subtitle_font = ImageFont.truetype(str(SERIF), 92)
    sub = ImageFont.truetype(str(SANS), 31)
    head = ImageFont.truetype(str(SANS_B), 24)
    body = ImageFont.truetype(str(SANS), 25)
    body_b = ImageFont.truetype(str(SANS_B), 25)
    small = ImageFont.truetype(str(SANS), 23)
    urlf = ImageFont.truetype(str(MONO), 24)
    foot = ImageFont.truetype(str(MONO), 16)
    foots = ImageFont.truetype(str(SANS), 16)

    d.text((90, 78), "PROJECT: UFO UNIQUEA · PUBLIC ARCHIVE", font=kicker, fill=TEAL)
    d.text((90, 124), "Uniquea", font=title, fill=INK)
    d.text((90, 250), "Public Archive", font=subtitle_font, fill=TEAL)
    d.text((90, 378), "The total work: master, tests, data, packets.", font=sub, fill=MUTED)
    d.rectangle([90, 440, 210, 448], fill=TEAL)

    d.rounded_rectangle([90, 490, 1310, 1350], radius=24, fill="white", outline=LINE, width=2)
    qr = qr_image(15).resize((675, 675), Image.Resampling.NEAREST)
    img.paste(qr, (140, 548))

    x = 880
    d.text((x, 548), "WHAT IS INSIDE", font=head, fill=TEAL)
    bullets = [
        ("Master: the public edition", "Uniquea-Master-Public.md"),
        ("Tests: SPARC, Hubble, EPR, π", "data, code, and results"),
        ("Workbooks and figures", "the working derivations"),
        ("Audit packets", "General and UCSD Physics"),
        ("Planck 1500 and corrections", "the rack and its errata"),
        ("Physical mechanism OPEN", "no promotion claimed"),
    ]
    y = 600
    for main, note in bullets:
        d.text((x, y), "•", font=body_b, fill=TEAL)
        yy = y
        for line in wrap(d, main, body, 380):
            d.text((x + 24, yy), line, font=body, fill=INK)
            yy += 31
        d.text((x + 24, yy + 2), note, font=small, fill=MUTED)
        y = yy + 38

    d.text((90, 1398), "Scan, or type:", font=small, fill=MUTED)
    d.text((90, 1434), URL, font=urlf, fill=TEAL)

    status = "One link. The working record, not a landing page."
    sy = 1500
    for line in wrap(d, status, small, 1220):
        d.text((90, sy), line, font=small, fill=MUTED)
        sy += 31

    d.line([90, 1668, 1310, 1668], fill=LINE, width=1)
    d.text((90, 1690), "github.com/phantomovanish/Uniquea", font=foot, fill=MUTED)
    d.text((1050, 1690), "No private review material", font=foots, fill=MUTED)

    img.save(OUT / "Uniquea_Public_Archive_QR.png")
    print("poster", img.size)


HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Uniquea — Public Archive QR card</title>
<style>
  @page {{ size: Letter; margin: 0; }}
  :root {{ --ink:{INK}; --teal:{TEAL}; --paper:{PAPER}; --line:{LINE}; --muted:{MUTED}; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:var(--paper); color:var(--ink); font-family: Georgia, "Times New Roman", serif; }}
  .page {{ width: 8.5in; height: 11in; margin: 0 auto; padding: 0.62in 0.8in 0.5in; background:var(--paper); display:flex; flex-direction:column; }}
  .kicker {{ font-family: Arial, Helvetica, sans-serif; font-size: 10.5px; letter-spacing: .22em; text-transform: uppercase; color: var(--teal); }}
  h1 {{ font-size: 62px; line-height: 1; margin: 8px 0 4px; font-weight: normal; letter-spacing: -.01em; }}
  h1 span {{ color: var(--teal); }}
  .sub {{ font-size: 20px; color: var(--muted); margin: 0 0 20px; }}
  .rule {{ height: 4px; background: var(--teal); width: 82px; margin: 0 0 22px; }}
  .card {{ background:#fff; border:1px solid var(--line); border-radius: 12px; padding: 26px 28px; display: grid; grid-template-columns: 3.9in 1fr; gap: 26px; align-items: center; }}
  .qr {{ width: 100%; display:block; }}
  .caption {{ font-family: Arial, Helvetica, sans-serif; font-size: 11px; color: var(--muted); text-align:center; margin-top: 7px; }}
  h2 {{ font-family: Arial, Helvetica, sans-serif; font-size: 11px; letter-spacing: .16em; text-transform: uppercase; color: var(--teal); margin: 0 0 8px; }}
  ul {{ margin: 0; padding: 0 0 0 15px; }}
  li {{ font-size: 14.5px; line-height: 1.32; margin: 0 0 8px; }}
  li strong {{ color: var(--teal); }}
  .urlbar {{ margin-top: 13px; padding: 9px 4px 0; border-top: 1px solid var(--line); font-family: Arial, Helvetica, sans-serif; font-size: 11px; color: var(--muted); display: flex; gap: 9px; align-items: baseline; flex-wrap: wrap; }}
  .url {{ font-family: "Courier New", monospace; font-size: 11px; color: var(--teal); letter-spacing: 0; }}
  .status {{ margin-top: 13px; padding: 10px 14px; background:#fff; border-left: 4px solid var(--teal); font-size: 12.8px; line-height: 1.4; }}
  .status strong {{ color: var(--teal); }}
  .lower {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 16px; }}
  .box {{ background:#fff; border:1px solid var(--line); border-radius: 10px; padding: 15px 16px 14px; }}
  .box p {{ font-size: 12.8px; line-height: 1.38; margin: 0; color: var(--ink); }}
  .foot {{ font-family: Arial, Helvetica, sans-serif; font-size: 10px; color: var(--muted); margin-top: auto; border-top: 1px solid var(--line); padding-top: 9px; display:flex; justify-content:space-between; gap: 12px; }}
</style>
</head>
<body>
<div class="page">
  <div class="kicker">Project: UFO Uniquea · public archive</div>
  <h1>Uniquea <span>Public Archive</span></h1>
  <p class="sub">The total work: master, tests, data, packets.</p>
  <div class="rule"></div>

  <div class="card">
    <div>
      <img class="qr" src="Uniquea_Public_Archive_QR_clean.png" alt="QR code for the public Uniquea archive">
      <div class="caption">Scan with any phone camera</div>
    </div>
    <div>
      <h2>What is inside</h2>
      <ul>
        <li><strong>Master:</strong> the public edition, Edition 2.2.</li>
        <li><strong>Tests:</strong> SPARC, Hubble, EPR, π precision.</li>
        <li><strong>Workbooks:</strong> the working derivations.</li>
        <li><strong>Figures:</strong> Nash Six, Universal Scale, study guides.</li>
        <li><strong>Audit packets:</strong> General and UCSD Physics.</li>
        <li><strong>Planck 1500:</strong> the rack and its corrections.</li>
        <li><strong>Status:</strong> physical mechanism OPEN.</li>
      </ul>
    </div>
  </div>

  <div class="urlbar">
    <span>Scan, or type:</span>
    <span class="url">{URL}</span>
  </div>

  <div class="status"><strong>One link.</strong> The working record, not a landing page. No chat link to expire.</div>

  <div class="lower">
    <div class="box">
      <h2>What this is</h2>
      <p>The public working record: the master, the tests, the data, the workbooks, the figures, the audit packets, the EPR work, and the Planck 1500 rack. Every claim is HAT-labeled.</p>
    </div>
    <div class="box">
      <h2>What this is not</h2>
      <p>Not a clinical record, a diagnosis, or a certified measure. Personal and medical material stays in the private Master. The physical mechanism remains OPEN.</p>
    </div>
  </div>

  <div class="foot">
    <span>Public archive: github.com/phantomovanish/Uniquea</span>
    <span>No private review material</span>
  </div>
</div>
</body>
</html>
"""


def build_card():
    html_path = OUT / "Uniquea_Public_Archive_QR_Card.html"
    html_path.write_text(HTML, encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1275, "height": 1650}, device_scale_factor=1)
        page.goto(html_path.as_uri())
        page.wait_for_timeout(600)
        page.pdf(path=str(OUT / "Uniquea_Public_Archive_QR_Card.pdf"), format="Letter",
                 print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        page.screenshot(path=str(OUT / "Uniquea_Public_Archive_QR_Card.png"), full_page=True)
        browser.close()
    print("card built")


if __name__ == "__main__":
    build_clean()
    build_poster()
    build_card()
