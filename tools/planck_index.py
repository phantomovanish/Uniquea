#!/usr/bin/env python3
"""List files in the archive with sizes, dates and optional hashes.

Replaces the one-line os.listdir snippet with something that does not
misreport directories, follow broken links, or die on a permission error.

Examples:
    python3 tools/planck_index.py
    python3 tools/planck_index.py docs --markdown /tmp/index.md
    python3 tools/planck_index.py . --json /tmp/index.json --no-hash
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", "node_modules"}
SKIP_FILES = {".DS_Store", "Thumbs.db", "desktop.ini"}


def human_size(n: int) -> str:
    """Return a compact binary size string (B, KiB, MiB, GiB)."""
    value = float(n)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{n} B"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect(root: Path, include_hidden: bool, do_hash: bool) -> tuple[list[dict], list[dict]]:
    rows: list[dict] = []
    errors: list[dict] = []

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRS and (include_hidden or not d.startswith("."))
        )

        for name in sorted(filenames, key=str.casefold):
            if name in SKIP_FILES or (not include_hidden and name.startswith(".")):
                continue
            path = current / name
            try:
                if path.is_symlink():
                    target = os.readlink(path)
                    stat = path.stat()
                    kind = "symlink"
                else:
                    target = ""
                    stat = path.stat()
                    kind = "file"
                row = {
                    "path": path.relative_to(root).as_posix(),
                    "bytes": stat.st_size,
                    "human": human_size(stat.st_size),
                    "modified_utc": datetime.fromtimestamp(
                        stat.st_mtime, tz=timezone.utc
                    ).strftime("%Y-%m-%d %H:%M"),
                    "kind": kind,
                }
                if target:
                    row["target"] = target
                if do_hash and kind == "file":
                    row["sha256"] = sha256_file(path)
                rows.append(row)
            except OSError as exc:
                errors.append({"path": str(path), "error": str(exc)})

    rows.sort(key=lambda r: r["path"].casefold())
    return rows, errors


def to_markdown(rows: list[dict], errors: list[dict], root: Path) -> str:
    total = sum(r["bytes"] for r in rows)
    lines = [
        f"# File index: `{root}`",
        "",
        f"{len(rows)} files, {human_size(total)} total.",
        "",
        "| File | Size | Modified (UTC) |",
        "|---|---:|---|",
    ]
    for r in rows:
        mark = " → `" + r["target"] + "`" if r.get("target") else ""
        lines.append(f"| `{r['path']}`{mark} | {r['human']} | {r['modified_utc']} |")
    if errors:
        lines += ["", "## Unreadable paths", ""]
        lines += [f"- `{e['path']}`: {e['error']}" for e in errors]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".", help="folder to index (default: .)")
    parser.add_argument("--markdown", metavar="FILE", help="write a Markdown table")
    parser.add_argument("--json", metavar="FILE", help="write JSON records")
    parser.add_argument("--no-hash", action="store_true", help="skip SHA-256 hashes")
    parser.add_argument("--include-hidden", action="store_true", help="include dot files")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 2

    rows, errors = collect(root, args.include_hidden, not args.no_hash)

    if args.markdown:
        Path(args.markdown).write_text(to_markdown(rows, errors, root), encoding="utf-8")
        print(f"Wrote {args.markdown} ({len(rows)} files)")
    if args.json:
        payload = {"root": str(root), "files": rows, "errors": errors}
        Path(args.json).write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Wrote {args.json} ({len(rows)} files)")
    if not args.markdown and not args.json:
        for r in rows:
            print(f"{r['human']:>10}  {r['path']}")
        print(f"\n{len(rows)} files, {human_size(sum(r['bytes'] for r in rows))} total.")
        if errors:
            print(f"{len(errors)} unreadable path(s).", file=sys.stderr)

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
