"""Run an edit on a crop of a part and splice it back (scripts/speed.py crop / splice): a spot works on tens of
thousands of faces instead of 3.4 M.  The edit must leave the crop's border edges alone (cuts >= 0.5 mm inside);
that is checked (the crop's open edges before == after) and the splice refuses otherwise.
on_crop(d, centre, radius, fn) -> d, seconds"""
import sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
import speed
import r6

PER_FACE = ("l", "cap", "src", "protect")


def _open_edges(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1).astype(np.int64)
    u, c = np.unique(e, axis=0, return_counts=True)
    return set(map(tuple, u[c == 1]))


def on_crop(d, c, r, fn, log=print):
    t = time.time()
    cen = speed.face_geometry(d["v"], d["f"])[0]
    Vs, Fs, fid, vid = speed.crop(d["v"], d["f"], c, r, cen)
    sub = {"v": Vs, "f": Fs.astype(np.int64)}
    for k in PER_FACE:
        sub[k] = d[k][fid]
    rim0 = _open_edges(sub["f"])
    out = fn(sub)
    n0 = len(vid)
    assert np.array_equal(out["v"][:n0], Vs), "crop: old vertices moved"
    rim1 = _open_edges(out["f"])
    if rim1 != rim0:
        raise RuntimeError(f"crop: the edit touched the crop border ({len(rim0 ^ rim1)} edges differ): enlarge the crop")
    V2, F2, pf = speed.splice(d["v"], d["f"], {k: d[k] for k in PER_FACE}, fid, vid, out["v"], out["f"],
                              {k: out[k] for k in PER_FACE})
    d2 = dict(d); d2.update(v=V2, f=F2.astype(np.int64), **pf)
    dt = time.time() - t
    log(f"    crop r {r} mm: {len(fid)} faces -> {len(out['f'])}, {dt:.1f} s")
    return d2, dt
