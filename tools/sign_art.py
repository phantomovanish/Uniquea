#!/usr/bin/env python3
"""Apply the owner's handwritten signature to the owner's own art.

Scope is deliberately explicit: research figures, gallery posters and charts,
the six deck illustration sets (cover + slides), and the LJHR / Tattoo Icons
tribute art. QR images, photographs, remote badges, and art belonging to other
artists are excluded.

Originals are copied once to a workspace backup outside the repository.
A public manifest records the original and signed SHA-256 for every file.
Re-running is safe: already-signed files are skipped unless --force is given.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SIG_DIR = ROOT / "docs" / "assets" / "signature"
MANIFEST = SIG_DIR / "signed_manifest.json"
BACKUP = Path("/home/ubuntu/uniquea_workspace/signature_backup_2026-12-02")

# The owner's research figures.
FIGURES = sorted((ROOT / "figures").glob("*.png"))

# Gallery posters and charts made for this repository. Photographs and
# screenshots in the gallery are deliberately excluded.
GALLERY_ART = [
    ROOT / "gallery/images/happy_fulcrum_unified_field.png",
    ROOT / "gallery/images/phantom_code_planck_1500_ladder.png",
    ROOT / "gallery/images/pi_digit_by_digit.png",
    ROOT / "gallery/images/universal_scale_poster.png",
]

# The six deck illustration sets. Every illustration is AI-generated for the
# owner's decks; see docs/decks/index.html for the provenance note.
DECK_COVERS = sorted((ROOT / "docs" / "decks" / "assets").glob("*/cover.jpg"))
DECK_SLIDES = sorted((ROOT / "docs" / "decks" / "assets").glob("*/slides/*.jpg"))
DECK_THUMBS = sorted((ROOT / "docs" / "decks" / "assets").glob("*/cover-thumb.jpg"))

# Tribute art made for this repository. QR images are excluded on purpose.
TRIBUTE_ART = [
    ROOT / "docs/tributes/ljhr-bill-reed/LJHR_Bill_Reed_Tribute_Card_1.png",
    ROOT / "docs/tributes/ljhr-bill-reed/LJHR_Bill_Reed_Tribute_Cards.png",
    ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Card_1.png",
    ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Card_2.png",
    ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Card_3.png",
    ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Card_4.png",
    ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Tribute_Cards.png",
    ROOT / "docs/tributes/tattoo-icons/Tattoo_Icons_Tribute_Poster.png",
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
        "note": "Signature placement manifest for owner-made art. QR codes and third-party art are excluded.",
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


def signature_mark(variant: str, width: int) -> Image.Image:
    source = SIG_DIR / f"signature_{variant}.png"
    mark = Image.open(source).convert("RGBA")
    height = round(mark.height * width / mark.width)
    return mark.resize((width, height), Image.LANCZOS)


def local_luminance(image: Image.Image, box: tuple[int, int, int, int]) -> float:
    crop = image.crop(box).convert("L")
    data = list(crop.getdata())
    return sum(data) / len(data)


def place_mark(
    image: Image.Image,
    variant: str,
    width: int,
    position: str,
    opacity: float = 1.0,
    halo: bool = True,
    margin_ratio: float = 0.035,
) -> tuple[int, int, int, int]:
    mark = signature_mark(variant, width)
    margin = max(8, int(min(image.width, image.height) * margin_ratio))
    if position == "bottom-right":
        x = image.width - mark.width - margin
        y = image.height - mark.height - margin
    elif position == "bottom-center":
        x = (image.width - mark.width) // 2
        y = image.height - mark.height - margin
    else:
        raise ValueError(f"Unknown position: {position}")

    alpha = mark.getchannel("A")
    if opacity < 1.0:
        alpha = alpha.point(lambda value: int(value * opacity))
        mark.putalpha(alpha)

    if halo:
        halo_alpha = alpha.filter(ImageFilter.MaxFilter(5))
        halo_alpha = halo_alpha.point(lambda value: int(value * 0.38))
        halo_colour = (255, 255, 255) if variant == "black" else (0, 0, 0)
        halo_image = Image.new("RGBA", mark.size, halo_colour + (0,))
        halo_image.putalpha(halo_alpha)
        image.alpha_composite(halo_image, (x, y))

    image.alpha_composite(mark, (x, y))
    return x, y, mark.width, mark.height


def choose_variant(image: Image.Image, position: str, width: int) -> str:
    mark = signature_mark("black", width)
    margin = max(8, int(min(image.width, image.height) * 0.035))
    if position == "bottom-right":
        x = image.width - mark.width - margin
        y = image.height - mark.height - margin
    else:
        x = (image.width - mark.width) // 2
        y = image.height - mark.height - margin
    box = (max(0, x), max(0, y), min(image.width, x + mark.width), min(image.height, y + mark.height))
    mean = local_luminance(image, box)
    return "white" if mean < 120 else "black"


def save_image(path: Path, image: Image.Image) -> None:
    if path.suffix.lower() in {".jpg", ".jpeg"}:
        image.convert("RGB").save(path, "JPEG", quality=95, subsampling=0, optimize=True)
    else:
        image.save(path, "PNG", optimize=True)


def sign_visible(path: Path, position: str, width_ratio: float, min_width: int, max_width: int) -> dict:
    image = Image.open(path).convert("RGBA")
    width = max(min_width, min(max_width, int(image.width * width_ratio)))
    variant = choose_variant(image, position, width)
    x, y, placed_width, placed_height = place_mark(
        image, variant, width, position, opacity=0.92, halo=True
    )
    save_image(path, image)
    return {
        "mode": "visible",
        "position": position,
        "variant": variant,
        "placed": {"x": x, "y": y, "width": placed_width, "height": placed_height},
    }


def sign_watermark(path: Path, width_ratio: float, opacity: float, y_ratio: float = 0.68) -> dict:
    image = Image.open(path).convert("RGBA")
    width = int(image.width * width_ratio)
    mark = signature_mark("black", width)
    alpha = mark.getchannel("A").point(lambda value: int(value * opacity))
    mark.putalpha(alpha)
    x = (image.width - mark.width) // 2
    y = int(image.height * y_ratio)
    image.alpha_composite(mark, (x, y))
    placed_width, placed_height = mark.size
    save_image(path, image)
    return {
        "mode": "watermark",
        "position": f"center at {y_ratio:.2f} height",
        "variant": "black",
        "opacity": opacity,
        "placed": {"x": x, "y": y, "width": placed_width, "height": placed_height},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Re-sign files even if the manifest says they are signed.")
    parser.add_argument("--dry-run", action="store_true", help="Report what would be signed without writing.")
    args = parser.parse_args()

    BACKUP.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    entries = {entry["path"]: entry for entry in manifest["entries"]}

    targets: list[tuple[Path, str, dict]] = []
    for path in FIGURES:
        targets.append((path, "visible", {"position": "bottom-right", "width_ratio": 0.075, "min_width": 56, "max_width": 220}))
    for path in GALLERY_ART:
        targets.append((path, "visible", {"position": "bottom-right", "width_ratio": 0.075, "min_width": 56, "max_width": 220}))
    for path in DECK_COVERS:
        targets.append((path, "visible", {"position": "bottom-center", "width_ratio": 0.08, "min_width": 56, "max_width": 180}))
    for path in DECK_SLIDES:
        targets.append((path, "visible", {"position": "bottom-center", "width_ratio": 0.07, "min_width": 48, "max_width": 160}))
    for path in TRIBUTE_ART:
        targets.append((path, "watermark", {"width_ratio": 0.24, "opacity": 0.08, "y_ratio": 0.68}))

    signed_count = 0
    skipped_count = 0
    for path, mode, options in targets:
        if not path.exists():
            print(f"MISSING {path.relative_to(ROOT)}")
            continue
        relative = str(path.relative_to(ROOT))
        current_hash = sha256(path)
        existing = entries.get(relative)
        if existing and existing.get("signed_sha256") == current_hash and not args.force:
            skipped_count += 1
            print(f"SKIP {relative} (already signed)")
            continue
        if existing and not args.force:
            skipped_count += 1
            print(f"SKIP {relative} (changed since signing; use --force)")
            continue
        print(f"SIGN {relative} [{mode}]")
        if args.dry_run:
            continue
        backup_file(path)
        original_hash = current_hash
        if mode == "visible":
            details = sign_visible(path, **options)
        else:
            details = sign_watermark(path, **options)
        entry = {
            "path": relative,
            "original_sha256": original_hash,
            "signed_sha256": sha256(path),
            "signed_at": datetime.now(timezone.utc).isoformat(),
            **details,
        }
        entries[relative] = entry
        signed_count += 1

    # Rebuild deck thumbnails from the signed covers so the preview matches.
    for thumb in DECK_THUMBS:
        cover = thumb.parent / "cover.jpg"
        if not cover.exists():
            continue
        relative = str(thumb.relative_to(ROOT))
        cover_hash = sha256(cover)
        current_hash = sha256(thumb) if thumb.exists() else ""
        existing = entries.get(relative)
        if existing and existing.get("source_sha256") == cover_hash and existing.get("signed_sha256") == current_hash and not args.force:
            continue
        print(f"THUMB {relative} from {cover.relative_to(ROOT)}")
        if args.dry_run:
            continue
        backup_file(thumb)
        with Image.open(cover) as source:
            thumb_image = source.convert("RGB")
            target_size = (640, 360)
            if thumb_image.size != target_size:
                thumb_image = thumb_image.resize(target_size, Image.LANCZOS)
            thumb_image.save(thumb, "JPEG", quality=90, optimize=True)
        entries[relative] = {
            "path": relative,
            "mode": "derived-thumbnail",
            "source": str(cover.relative_to(ROOT)),
            "source_sha256": cover_hash,
            "signed_sha256": sha256(thumb),
            "signed_at": datetime.now(timezone.utc).isoformat(),
        }

    manifest["entries"] = sorted(entries.values(), key=lambda entry: entry["path"])
    if not args.dry_run:
        save_manifest(manifest)
    print(f"\nSigned: {signed_count}; skipped: {skipped_count}; manifest entries: {len(manifest['entries'])}")
    print(f"Manifest: {MANIFEST.relative_to(ROOT)}")
    print(f"Backup: {BACKUP}")


if __name__ == "__main__":
    main()
