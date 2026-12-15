#!/usr/bin/env python
"""npz_store.py - lossless de-duplicating store for working meshes (npz / npy).

Why (owner 2026-12-15: "Why you won't color and fix in same model and always copy ... which fills storage"):
every colour step saved a FULL copy of the mesh (vertices + faces, ~50-130 MB) although only the colour per
triangle changed (~2 MB). projects/ held ~85 GB of npz. Rounds are training data (keep-all-rounds rule), so
nothing is thrown away: each array is stored ONCE, compressed, by its content hash, and the npz is replaced by
a small manifest `<name>.npz.packed.json`. Restoring gives back the same arrays (same keys, order, dtype,
shape, bytes); verified before any original is removed.

Store: <root>/.npzstore/<h[:2]>/<h>.npz (one array 'a', deflate). One store per --store (default projects/.npzstore).

Use:
  python scripts/npz_store.py pack   projects/<job> [more dirs] [--dry] [--min-mb 5] [--recent-min 180] [--exclude SUBSTR]
  python scripts/npz_store.py unpack path/to/x.npz [...]   # or a directory: everything under it
  python scripts/npz_store.py stats  projects
  python scripts/npz_store.py gc                           # drop store objects no manifest uses

Transparent: the e3d venv's sitecustomize.py patches numpy.load, so np.load("x.npz") on a packed file restores
it first (unpack) and loads it. Scripts need no change.
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time, zipfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STORE = ROOT / "projects" / ".npzstore"
SUFFIX = ".packed.json"


def _c(a: np.ndarray) -> np.ndarray:
    """C-contiguous copy that keeps 0-d arrays 0-d (np.ascontiguousarray makes them 1-d)."""
    return a if a.flags.c_contiguous else a.copy(order="C")


def _hash(a: np.ndarray) -> str:
    a = _c(a)
    h = hashlib.blake2b(digest_size=20)
    h.update(a.dtype.str.encode()); h.update(repr(a.shape).encode())
    h.update(memoryview(a).cast("B") if a.size else b"")
    return h.hexdigest()


def _obj(store: Path, h: str) -> Path:
    return store / h[:2] / f"{h}.npz"


def _put(store: Path, h: str, a: np.ndarray) -> int:
    p = _obj(store, h)
    if p.exists():
        return 0
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(f".tmp{os.getpid()}")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        with z.open("a.npy", "w", force_zip64=True) as f:
            np.lib.format.write_array(f, _c(a), allow_pickle=False)
    os.replace(tmp, p)
    return p.stat().st_size


def _get(store: Path, h: str) -> np.ndarray:
    with np.load(_obj(store, h), allow_pickle=False) as z:
        return z["a"]


def _read(path: Path):
    """-> (list of (key, array), meta) or raises."""
    if path.suffix == ".npy":
        return [("__npy__", np.load(path, allow_pickle=False))], {"kind": "npy"}
    with zipfile.ZipFile(path) as zf:
        comp = any(i.compress_type != zipfile.ZIP_STORED for i in zf.infolist())
    with np.load(path, allow_pickle=False) as z:
        items = [(k, z[k]) for k in z.files]
    return items, {"kind": "npz", "compressed": comp}


def pack_file(path: Path, store: Path, dry: bool = False) -> dict:
    size = path.stat().st_size
    items, meta = _read(path)
    keys, new_bytes = [], 0
    for k, a in items:
        h = _hash(a)
        keys.append({"key": k, "h": h, "dtype": a.dtype.str, "shape": list(a.shape)})
        if not dry:
            new_bytes += _put(store, h, a)
    if dry:
        return {"path": str(path), "size": size, "keys": keys}
    # verify every array comes back identical before removing the original
    for (k, a), e in zip(items, keys):
        b = _get(store, e["h"])
        if b.dtype != a.dtype or b.shape != a.shape or b.tobytes() != _c(a).tobytes():
            raise RuntimeError(f"verify failed {path}:{k}")
    st = path.stat()
    man = {"format": 1, "store": os.path.relpath(store, path.parent), "orig_size": size,
           "orig_mtime": st.st_mtime, **meta, "keys": keys}
    mp = path.with_name(path.name + SUFFIX)
    mp.write_text(json.dumps(man, indent=0))
    os.utime(mp, (st.st_atime, st.st_mtime))
    path.unlink()
    return {"path": str(path), "size": size, "new_store_bytes": new_bytes}


def unpack_file(path: Path) -> Path:
    """path = the original x.npz / x.npy (or its manifest). Restores it and removes the manifest."""
    path = Path(str(path)[: -len(SUFFIX)]) if str(path).endswith(SUFFIX) else Path(path)
    mp = path.with_name(path.name + SUFFIX)
    if path.exists() and not mp.exists():
        return path
    man = json.loads(mp.read_text())
    store = (mp.parent / man["store"]).resolve()
    arrays = [(e["key"], _get(store, e["h"])) for e in man["keys"]]
    tmp = path.with_name(path.name + f".restore{os.getpid()}")
    if man["kind"] == "npy":
        with open(tmp, "wb") as f:
            np.save(f, arrays[0][1], allow_pickle=False)
    else:
        with open(tmp, "wb") as f:
            (np.savez_compressed if man.get("compressed") else np.savez)(f, **dict(arrays))
    os.replace(tmp, path)
    os.utime(path, (time.time(), man["orig_mtime"]))
    mp.unlink()
    return path


def _candidates(dirs, min_mb, recent_min, exclude, store):
    now = time.time()
    for d in dirs:
        for p in Path(d).rglob("*"):
            if p.suffix not in (".npz", ".npy") or not p.is_file():
                continue
            s = str(p)
            if str(store) in s or any(x in s for x in exclude):
                continue
            st = p.stat()
            if st.st_size < min_mb * 1e6 or now - st.st_mtime < recent_min * 60:
                continue
            yield p


def cmd_pack(a):
    store = Path(a.store).resolve()
    seen, tot, after, n, bad = set(), 0, 0, 0, []
    for p in _candidates(a.dirs, a.min_mb, a.recent_min, a.exclude, store):
        try:
            r = pack_file(p, store, dry=a.dry)
        except Exception as e:  # pickled/odd files stay as they are
            bad.append(f"{p}: {e}"); continue
        n += 1; tot += r["size"]
        if a.dry:
            for e in r["keys"]:
                if e["h"] not in seen and not _obj(store, e["h"]).exists():
                    seen.add(e["h"]); after += int(np.prod(e["shape"]) * np.dtype(e["dtype"]).itemsize)
        else:
            after += r["new_store_bytes"]
        if n % 25 == 0:
            print(f"  {n} files, {tot/1e9:.2f} GB in, {after/1e9:.2f} GB {'unique raw' if a.dry else 'stored'}", flush=True)
    print(f"{'DRY ' if a.dry else ''}packed {n} files {tot/1e9:.2f} GB -> "
          f"{after/1e9:.2f} GB {'unique raw (before deflate)' if a.dry else 'new store bytes'}; skipped {len(bad)}")
    for b in bad[:20]:
        print("  skip", b)


def cmd_unpack(a):
    for t in a.paths:
        t = Path(t)
        ms = list(t.rglob("*" + SUFFIX)) if t.is_dir() else [t]
        for m in ms:
            print("restored", unpack_file(m))


def cmd_stats(a):
    n = orig = 0
    for m in Path(a.dirs[0]).rglob("*" + SUFFIX):
        n += 1; orig += json.loads(m.read_text())["orig_size"]
    store = Path(a.store)
    used = sum(p.stat().st_size for p in store.rglob("*.npz")) if store.exists() else 0
    print(f"{n} packed files, original {orig/1e9:.2f} GB, store {used/1e9:.2f} GB")


def cmd_gc(a):
    store = Path(a.store).resolve()
    used = set()
    for m in (ROOT / "projects").rglob("*" + SUFFIX):
        used.update(e["h"] for e in json.loads(m.read_text())["keys"])
    freed = 0
    for p in store.rglob("*.npz"):
        if p.stem not in used:
            freed += p.stat().st_size
            if not a.dry:
                p.unlink()
    print(f"{'would free' if a.dry else 'freed'} {freed/1e9:.2f} GB")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", default=str(DEFAULT_STORE))
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("pack"); p.add_argument("dirs", nargs="+"); p.add_argument("--dry", action="store_true")
    p.add_argument("--min-mb", type=float, default=5); p.add_argument("--recent-min", type=float, default=180)
    p.add_argument("--exclude", action="append", default=[])
    p = sp.add_parser("unpack"); p.add_argument("paths", nargs="+")
    p = sp.add_parser("stats"); p.add_argument("dirs", nargs="*", default=[str(ROOT / "projects")])
    p = sp.add_parser("gc"); p.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    {"pack": cmd_pack, "unpack": cmd_unpack, "stats": cmd_stats, "gc": cmd_gc}[a.cmd](a)


if __name__ == "__main__":
    main()
