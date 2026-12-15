"""selftest for npz_store.py: pack -> verify dedup -> transparent np.load -> unpack round trip. No network."""
import json, os, sys, tempfile, zipfile
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import npz_store as S

ok = 0
def check(c, msg):
    global ok
    if not c:
        raise SystemExit(f"FAIL {msg}")
    ok += 1; print("ok", msg)

with tempfile.TemporaryDirectory() as td:
    td = Path(td); store = td / ".npzstore"; job = td / "job"; (job / "r1").mkdir(parents=True); (job / "r2").mkdir()
    rng = np.random.default_rng(1)
    v = rng.random((20000, 3)); f = rng.integers(0, 20000, (40000, 3)).astype(np.int64)
    l1 = rng.integers(0, 5, 40000).astype(np.uint8); l2 = l1.copy(); l2[:100] = 7
    np.savez(job / "r1" / "a.npz", v=v, f=f, l=l1, ppm=np.float64(80.0), vt=v[:, :2].T)                       # uncompressed, like the job files
    np.savez_compressed(job / "r2" / "b.npz", f=f, v=v, l=l2, z=np.zeros(0, np.int32))
    np.save(job / "r2" / "c.npy", v)
    np.savez(job / "r2" / "obj.npz", o=np.array([{"x": 1}], dtype=object))   # pickled: must be skipped
    for p in job.rglob("*.np*"):
        os.utime(p, (1e9, 1e9))
    S.main(["--store", str(store), "pack", str(job), "--min-mb", "0", "--recent-min", "0"])
    check(not (job / "r1" / "a.npz").exists() and (job / "r1" / "a.npz.packed.json").exists(), "a.npz packed")
    check((job / "r2" / "obj.npz").exists(), "object-array npz left alone")
    objs = list(store.rglob("*.npz"))
    check(len(objs) == 7, f"dedup: 7 unique arrays stored (v, f, l1, l2, empty, 0-d, transposed), got {len(objs)}")
    man = json.loads((job / "r2" / "b.npz.packed.json").read_text())
    check([e["key"] for e in man["keys"]] == ["f", "v", "l", "z"] and man["compressed"], "key order + compression kept")
    # transparent load via the sitecustomize hook (only when run in the e3d venv)
    z = np.load(job / "r1" / "a.npz")
    if getattr(np.load, "__module__", "") == "sitecustomize":
        check(np.array_equal(z["l"], l1) and np.array_equal(z["v"], v) and z["ppm"].shape == () and np.array_equal(z["vt"], v[:, :2].T), "np.load auto-restores a packed npz (0-d + non-contiguous kept)")
        check(not (job / "r1" / "a.npz.packed.json").exists(), "manifest removed after restore")
        check(zipfile.ZipFile(job / "r1" / "a.npz").infolist()[0].compress_type == zipfile.ZIP_STORED,
              "restored uncompressed like the original")
        check(abs(os.path.getmtime(job / "r1" / "a.npz") - 1e9) < 2, "mtime restored")
    z.close()
    S.main(["--store", str(store), "unpack", str(job)])
    b = np.load(job / "r2" / "b.npz")
    check(b.files == ["f", "v", "l", "z"] and np.array_equal(b["l"], l2) and b["z"].dtype == np.int32, "unpack b.npz exact")
    b.close()
    c = np.load(job / "r2" / "c.npy")
    check(c.dtype == v.dtype and np.array_equal(c, v), "npy round trip")
    S.main(["--store", str(store), "gc"])
print(f"selftest_npz_store: {ok} checks passed")
