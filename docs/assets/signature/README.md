# Owner’s signature

**Stephen M. Griffin · Phantom O’Vanish · Uniquea / Project UFO**

This folder carries the owner’s handwritten signature as a transparent image. The mark is extracted from the owner’s own handwritten signature on paper. The source photograph stays outside the public repository; only the cleaned mark is published.

## Files

| File | Use |
|---|---|
| `signature_black.png` | Black mark for light backgrounds |
| `signature_white.png` | White mark for dark backgrounds |
| `signature_halo.png` | Black mark with a soft white halo for mixed light backgrounds |
| `signature_halo_dark.png` | White mark with a soft black halo for mixed dark backgrounds |
| `signature_preview.png` | Visual check of all four treatments |
| `signed_manifest.json` | SHA-256 manifest for the signed raster art |
| `signed_pdfs_manifest.json` | SHA-256 manifest for the signed PDFs |

## Where the signature is applied

The signature goes on the owner’s own art:

- the research figures in `figures/`;
- the owner-made gallery posters and charts in `gallery/images/` (the hand-math photographs, whiteboard photographs, and code screenshot are excluded);
- the six deck covers, cover thumbnails, and slide images in `docs/decks/assets/`;
- the six deck PDFs;
- the LJHR and Tattoo Icons tribute PNGs and PDFs;
- the public page footers, with the caption “Stephen M. Griffin · Phantom O’Vanish — Owner and author, Uniquea / Project UFO.”

The signature is **not** applied to photographs, QR codes, remote badges, third-party artwork, or the private family and medical material that stays outside the public repository.

## How it is applied

- `tools/make_signature_assets.py` builds the transparent signature images from the handwritten source.
- `tools/sign_art.py` places a visible mark at the bottom-right of the research figures and gallery posters/charts, at the bottom-center of the deck art, and a soft 8% watermark on the tribute art. It chooses black or white from the local background and writes `signed_manifest.json`.
- `tools/sign_pdfs.py` rebuilds the deck PDFs from the signed slides and stamps the tribute PDFs with the same 8% watermark. It writes `signed_pdfs_manifest.json`.

## Verification

The manifest records the original and signed SHA-256 for every file. The QR codes in the tribute art still decode to the public repository:

```text
https://github.com/phantomovanish/Uniquea
```

The PDF page sizes and page counts are unchanged. The signature is a mark of authorship, not a scientific claim, endorsement, or medical statement.
