#!/usr/bin/env python3
"""Carry the owner's signature into the printable PDFs.

Deck PDFs are rebuilt from the signed slide JPEGs at the same 1280 x 720 page
size. Tribute PDFs are rendered at print resolution, watermarked with the same
8% mark used on the PNG previews, and rebuilt at the original page size.

Originals are backed up once outside the repository. A manifest records the
original and signed SHA-256 for every PDF.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SIG_DIR = ROOT / "docs" / "assets" / "signature"
MANIFEST = SIG_DIR / "signed_pdfs_manifest.json"
BACKUP = Path("/home/ubuntu/uniquea_workspace/signature_backup_2026-12-02")
SIGNATURE = SIG_DIR / "signature_black.png"

DECK_PDFS = sorted((ROOT / "docs" / "decks" / "assets").glob("*/*.pdf"))

# PDF, render DPI, mark width ratio, opacity, top-of-mark ratio.
TRIBUTE_PDFS = [
    (ROOT / "docs/tributes/ljhr-bill-reed/LJHR_Bill_Reed_Tribute_Card_1.pdf", 300, 0.24, 0.08, 0.68),
    (ROOT / "docs/tributes/ljhr-bill-reed/LJHR_Bill_Reed_Tribute_Cards.pdf", 300, 0.24, 0.08, 0.68),
    (ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Card_1.pdf", 300, 0.24, 0.08, 0.68),
    (ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Card_2.pdf", 300, 0.24, 0.08, 0.68),
    (ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Card_3.pdf", 300, 0.24, 0.08, 0.68),
    (ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Card_4.pdf", 300, 0.24, 0.08, 0.68),
    (ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Tribute_Cards.pdf", 300, 0.24, 0.08, 0.68),
    (ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Tribute_Poster.pdf", 200, 0.24, 0.08, 0.68),
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return {
        "project": "Uniquea / Project UFO",
        "owner": "Stephen M. Griffin / Phantom O'Vanish",
        "note": "PDF signature manifest. Deck PDFs are rebuilt from signed slides; tribute PDFs carry the 8% watermark.",
        "entries": [],
    }


def save_manifest(manifest: dict) -> None:
    manifest["updated"] = datetime.now(timezone.utc).isoformat()
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")


def backup_file(path: Path) -> None:
    destination = BACKUP / path.relative_to(ROOT)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        shutil.copy2(path, destination)


def page_count(path: Path) -> int:
    output = subprocess.check_output(["pdfinfo", str(path)], text=True)
    for line in output.splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[1])
    raise RuntimeError(f"Could not read page count for {path}")


def watermark_image(image: Image.Image, width_ratio: float, opacity: float, y_ratio: float) -> None:
    mark = Image.open(SIGNATURE).convert("RGBA")
    width = int(image.width * width_ratio)
    height = round(mark.height * width / mark.width)
    mark = mark.resize((width, height), Image.LANCZOS)
    alpha = mark.getchannel("A").point(lambda value: int(value * opacity))
    mark.putalpha(alpha)
    x = (image.width - mark.width) // 2
    y = int(image.height * y_ratio)
    image.alpha_composite(mark, (x, y))


def sign_tribute_pdf(path: Path, dpi: int, width_ratio: float, opacity: float, y_ratio: float) -> dict:
    count = page_count(path)
    rendered: list[Image.Image] = []
    with tempfile.TemporaryDirectory() as temporary:
        temporary_path = Path(temporary)
        for page in range(1, count + 1):
            prefix = temporary_path / f"page-{page:02d}"
            subprocess.run(
                [
                    "pdftoppm",
                    "-png",
                    "-r",
                    str(dpi),
                    "-f",
                    str(page),
                    "-l",
                    str(page),
                    "-singlefile",
                    str(path),
                    str(prefix),
                ],
                check=True,
            )
            image = Image.open(prefix.with_suffix(".png")).convert("RGBA")
            watermark_image(image, width_ratio, opacity, y_ratio)
            rendered.append(image.convert("RGB"))
    first, *rest = rendered
    first.save(path, "PDF", resolution=dpi, save_all=True, append_images=rest, quality=92)
    return {
        "mode": "tribute-watermark",
        "pages": count,
        "dpi": dpi,
        "width_ratio": width_ratio,
        "opacity": opacity,
        "y_ratio": y_ratio,
    }


def sign_deck_pdf(path: Path) -> dict:
    slides = sorted((path.parent / "slides").glob("*.jpg"))
    if not slides:
        raise RuntimeError(f"No slides found for {path}")
    images = [Image.open(slide).convert("RGB") for slide in slides]
    first, *rest = images
    first.save(path, "PDF", resolution=72, save_all=True, append_images=rest, quality=92)
    return {
        "mode": "deck-rebuild",
        "pages": len(images),
        "source": str(path.parent.relative_to(ROOT) / "slides"),
        "page_size": f"{first.width} x {first.height} pt",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    BACKUP.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    entries = {entry["path"]: entry for entry in manifest["entries"]}

    targets: list[tuple[Path, str, dict]] = []
    for path in DECK_PDFS:
        targets.append((path, "deck", {}))
    for path, dpi, width_ratio, opacity, y_ratio in TRIBUTE_PDFS:
        targets.append(
            (
                path,
                "tribute",
                {"dpi": dpi, "width_ratio": width_ratio, "opacity": opacity, "y_ratio": y_ratio},
            )
        )

    signed = 0
    skipped = 0
    for path, mode, options in targets:
        relative = str(path.relative_to(ROOT))
        current = sha256(path)
        existing = entries.get(relative)
        if existing and existing.get("signed_sha256") == current and not args.force:
            skipped += 1
            print(f"SKIP {relative} (already signed)")
            continue
        if existing and not args.force:
            skipped += 1
            print(f"SKIP {relative} (changed since signing; use --force)")
            continue
        print(f"SIGN {relative} [{mode}]")
        if args.dry_run:
            continue
        backup_file(path)
        original = current
        if mode == "deck":
            details = sign_deck_pdf(path)
        else:
            details = sign_tribute_pdf(path, **options)
        entries[relative] = {
            "path": relative,
            "original_sha256": original,
            "signed_sha256": sha256(path),
            "signed_at": datetime.now(timezone.utc).isoformat(),
            **details,
        }
        signed += 1

    manifest["entries"] = sorted(entries.values(), key=lambda entry: entry["path"])
    if not args.dry_run:
        save_manifest(manifest)
    print(f"\nSigned PDFs: {signed}; skipped: {skipped}; manifest entries: {len(manifest['entries'])}")
    print(f"Manifest: {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
