# Uniquea Public Archive — QR Card

**One link. The working record, not a landing page.**

The card points at the public Uniquea repository: <https://github.com/phantomovanish/Uniquea>. Every archive QR in this folder decodes to that address. The card does not point at this folder, at a link board, or at a chat link that can expire.

## Files

| File | What it is |
|---|---|
| `Uniquea_Public_Archive_QR_Card.pdf` | One-page Letter card, ready to print or attach to an email |
| `Uniquea_Public_Archive_QR.png` | Poster, 1400 × 1800 px |
| `Uniquea_Public_Archive_QR_clean.png` | Clean QR, 810 × 810 px, error correction H |
| `build_archive_card.py` | Rebuild script for all three |

The card lists what the repository contains: the public master, the tests, the data, the workbooks, the figures, the audit packets, the EPR work, and the Planck 1500 rack and its corrections. It states the boundary: this is a public working record, not a clinical record, a diagnosis, or a certified measure. The physical mechanism remains **OPEN**.

## Verification

| Check | Result |
|---|---|
| QR target | `https://github.com/phantomovanish/Uniquea` |
| Decode, clean QR | Passed with `zbarimg` |
| Decode, poster | Passed with `zbarimg` |
| Decode, printed card | Passed after rendering the PDF at 200 dpi |
| PDF page count | 1 page, Letter (612 × 792 pt) |
| Private review material | None |

The SHA-256 of the published card is `6b3396019bf2a8db7b115f3a91ae98855d00638b4eced483ae325a87b4a643a2`.

## Rebuild

The script needs Python 3 with `qrcode[pil]`, Pillow, and Playwright with Chromium at `/usr/bin/chromium`:

```bash
cd docs/link-package/archive
python3 build_archive_card.py
zbarimg --quiet --raw Uniquea_Public_Archive_QR_clean.png
```

The decode must print `https://github.com/phantomovanish/Uniquea`. If it prints anything else, stop and rebuild before publishing.

## What this card is not

It is not a clinical record, a diagnosis, or a certified measure. Personal and medical material stays in the private Master. The card carries no private review image, stage table, or patient material. The corrections it points to are arithmetic and wording corrections; they do not promote the model.
