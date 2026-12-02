# Tools

Small, dependency-free helpers for the public archive.

## `ring_level_ledger.py`

Reconciles reported scores, a ring-to-level progression rule, opponent control, a John Nash best-response check, a Samuelson supply-demand check, and a vertical-depth (P<sub>v</sub>) sensitivity. It is an IQ-style consistency model, not a clinical test or a diagnosis.

```bash
python3 tools/ring_level_ledger.py \
  --scores 110 120 130 \
  --base 120 \
  --points-per-level 8 \
  --rings 3 \
  --target 128 \
  --out ./ledger_example
```

The defaults are illustrative. The script writes `ledger.json` and prints the verdict. The public method page is at `docs/iq-ledger/`.

## `planck_index.py`

Lists files with sizes, modification dates, and optional SHA-256 hashes. It walks a folder safely: it skips `.git` and cache folders, does not follow directory symlinks, records broken links as errors instead of crashing, and can write Markdown or JSON.

```bash
python3 tools/planck_index.py                 # plain list of the current folder
python3 tools/planck_index.py docs            # list the docs folder
python3 tools/planck_index.py . --markdown index.md --no-hash
python3 tools/planck_index.py . --json index.json
```

The default is to hash every regular file. Use `--no-hash` for a quick size listing.

### Why not `os.listdir` and `os.path.getsize`?

A one-line loop like this is tempting:

```python
files = sorted(os.listdir('.'))
for f in files:
    size = os.path.getsize(f) if os.path.isfile(f) else 0
    print(f"{f} ({size} bytes)")
```

It has four problems:

1. `os.path.getsize` on a directory reports the directory entry's size, not the size of its contents; the `else 0` branch is also wrong, because a directory is not zero bytes.
2. It depends on the current working directory and prints bare names, not paths.
3. It follows symlinks and raises `FileNotFoundError` on a broken one.
4. A single permission error stops the whole loop.

`planck_index.py` handles those cases and adds human-readable sizes, UTC dates, and optional hashes.
