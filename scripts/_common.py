"""Shared helpers: .env loading, key lookup, file discovery, parallel map, CLI flags.

Every pipeline script imports from here. Nothing in this module needs network
access or any third-party package beyond the standard library.
"""

from __future__ import annotations

import argparse
import concurrent.futures as _cf
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # the figurines/ directory

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


# --------------------------------------------------------------------------
# .env
# --------------------------------------------------------------------------
def load_dotenv(path: Path | None = None) -> None:
    """Populate os.environ from figurines/.env.

    Existing environment variables always win, so `set -a; source .env; set +a`
    (the documented POSIX flow) keeps working unchanged.  This exists so the
    pipeline also runs on Windows PowerShell, where `source` does not.
    """
    path = path or (ROOT / ".env")
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        os.environ.setdefault(key, val)


def require_key(name: str) -> str:
    """Return an API key or exit with an actionable message."""
    load_dotenv()
    val = os.environ.get(name)
    if not val:
        sys.exit(
            f"{name} is not set.\n"
            f"  Put it in {ROOT / '.env'} as {name}=...\n"
            f"  (or export it:  set -a; source .env; set +a)"
        )
    return val


# --------------------------------------------------------------------------
# file discovery
# --------------------------------------------------------------------------
def image_files(target: str | Path, limit: int | None = None) -> list[Path]:
    """Accept a single image path or a directory of images. Sorted, stable."""
    p = Path(target)
    if p.is_file():
        found = [p]
    elif p.is_dir():
        found = sorted(
            f for f in p.iterdir()
            if f.is_file() and f.suffix.lower() in IMAGE_EXTS
        )
    else:
        sys.exit(f"No such file or directory: {p}")
    if not found:
        sys.exit(f"No images found in {p} (looked for {', '.join(sorted(IMAGE_EXTS))})")
    return found[:limit] if limit else found


# --------------------------------------------------------------------------
# parallelism
# --------------------------------------------------------------------------
def parallel_map(fn, items, workers: int = 5, label: str = "item"):
    """Run fn over items with a thread pool. Exceptions are caught and reported,
    never raised, so one bad image cannot kill a batch. Returns a list of
    (item, result_or_None, error_or_None) in input order."""
    if workers <= 1 or len(items) == 1:
        out = []
        for it in items:
            try:
                out.append((it, fn(it), None))
            except Exception as exc:  # noqa: BLE001
                print(f"  !! {label} {it}: {exc}", file=sys.stderr)
                out.append((it, None, exc))
        return out

    results: dict = {}
    with _cf.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fn, it): it for it in items}
        for fut in _cf.as_completed(futures):
            it = futures[fut]
            try:
                results[it] = (fut.result(), None)
            except Exception as exc:  # noqa: BLE001
                print(f"  !! {label} {it}: {exc}", file=sys.stderr)
                results[it] = (None, exc)
    return [(it, *results[it]) for it in items]


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def add_common_args(ap: argparse.ArgumentParser, default_out: str | None = None):
    ap.add_argument("-o", "--output-dir", default=default_out,
                    help="output directory (created if missing)")
    ap.add_argument("-n", "--limit", type=int, default=None,
                    help="process only the first N inputs")
    ap.add_argument("-w", "--workers", type=int, default=5,
                    help="parallel workers (default 5)")
    return ap


def ensure_dir(p: str | Path) -> Path:
    p = Path(p)
    p.mkdir(parents=True, exist_ok=True)
    return p


def skip_existing(dest: Path) -> bool:
    """Idempotency guard used by every generating script."""
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  = {dest.name} exists, skipping (delete it to regenerate)")
        return True
    return False


# --------------------------------------------------------------------------
# palette parsing
# --------------------------------------------------------------------------
def parse_hex(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) == 8:  # RGBA -> drop alpha
        h = h[:6]
    if len(h) != 6:
        raise ValueError(f"bad hex colour: #{h}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def parse_palette(s: str) -> list[tuple[int, int, int]]:
    cols = [c for c in s.replace(";", ",").split(",") if c.strip()]
    if not cols:
        raise ValueError("empty palette")
    return [parse_hex(c) for c in cols]


def hex_of(rgb) -> str:
    return "#%02X%02X%02X" % (int(rgb[0]), int(rgb[1]), int(rgb[2]))
