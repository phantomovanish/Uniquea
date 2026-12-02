#!/usr/bin/env python3
"""Build transparent signature assets from the owner's handwritten mark.

Input:  /home/ubuntu/upload/IMG_0151.jpeg
Output: docs/assets/signature/signature_black.png
        docs/assets/signature/signature_white.png
        docs/assets/signature/signature_halo.png
        docs/assets/signature/signature_preview.png
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path("/home/ubuntu/upload/IMG_0151.jpeg")
OUT = ROOT / "docs" / "assets" / "signature"
OUT.mkdir(parents=True, exist_ok=True)


def build() -> None:
    gray = Image.open(SOURCE).convert("L")

    # The photograph is underexposed and has a dark vignette. Crop away the
    # paper edges, then keep pixels darker than the paper. The ink centres sit
    # near 65-70 on this scan; the paper sits near 80-100. Keep only large
    # connected components so paper grain and dust do not become part of the
    # mark.
    gray = gray.crop((80, 10, 1550, 1000))
    ink = np.array(gray) < 70
    labels, count = ndimage.label(ink, structure=np.ones((3, 3)))
    sizes = ndimage.sum(ink, labels, range(1, count + 1))
    keep = np.zeros_like(ink)
    for index, size in enumerate(sizes, start=1):
        if size >= 120:
            keep |= labels == index
    alpha = Image.fromarray((keep * 255).astype("uint8"))
    alpha = alpha.filter(ImageFilter.MedianFilter(3))

    # Crop to the ink, with a little breathing room.
    bbox = alpha.getbbox()
    if bbox is None:
        raise RuntimeError("No dark ink found in the signature image")
    pad = 12
    left = max(0, bbox[0] - pad)
    top = max(0, bbox[1] - pad)
    right = min(alpha.width, bbox[2] + pad)
    bottom = min(alpha.height, bbox[3] + pad)
    alpha = alpha.crop((left, top, right, bottom))

    black = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
    black.putalpha(alpha)

    white = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    white.putalpha(alpha)

    # A black mark with a soft white halo reads on both dark and light art.
    halo_alpha = alpha.filter(ImageFilter.MaxFilter(9))
    halo_alpha = halo_alpha.point(lambda p: int(p * 0.9))
    halo = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    halo.putalpha(halo_alpha)
    halo.alpha_composite(black)

    # The dark-background counterpart: a white mark with a soft black halo.
    dark_halo_alpha = alpha.filter(ImageFilter.MaxFilter(9))
    dark_halo_alpha = dark_halo_alpha.point(lambda p: int(p * 0.9))
    dark_halo = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
    dark_halo.putalpha(dark_halo_alpha)
    dark_halo.alpha_composite(white)

    black.save(OUT / "signature_black.png")
    white.save(OUT / "signature_white.png")
    halo.save(OUT / "signature_halo.png")
    dark_halo.save(OUT / "signature_halo_dark.png")

    # Preview all four treatments for a single visual check.
    target_w = 760
    panels = [
        ("black on white", black, "white"),
        ("white on dark", white, (12, 14, 18)),
        ("halo on white", halo, "white"),
        ("halo on dark", dark_halo, (12, 14, 18)),
    ]
    rendered = []
    for label, mark, background in panels:
        target_h = round(mark.height * target_w / mark.width)
        resized = mark.resize((target_w, target_h), Image.LANCZOS)
        panel = Image.new("RGB", (target_w + 40, target_h + 40), background)
        panel.paste(resized, (20, 20), resized)
        ImageDraw.Draw(panel).text((8, 4), label, fill=(180, 40, 40) if background == "white" else (255, 220, 120))
        rendered.append(panel)
    preview = Image.new(
        "RGB",
        (target_w + 80, sum(panel.height for panel in rendered) + 20),
        (240, 240, 240),
    )
    y = 10
    for panel in rendered:
        preview.paste(panel, (20, y))
        y += panel.height
    preview.save(OUT / "signature_preview.png")

    print("black", black.size)
    print("white", white.size)
    print("halo", halo.size)
    print("halo_dark", dark_halo.size)
    print("preview", preview.size)


if __name__ == "__main__":
    build()
