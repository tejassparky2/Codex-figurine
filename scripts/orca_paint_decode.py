"""Decode Orca / Bambu `paint_color` per-triangle paint, INCLUDING brush-subdivided triangles.

When a user brush-paints in Snapmaker Orca / Bambu Studio and saves, triangles that the brush cut
are stored as TriangleSelector trees (long hex strings such as "88880C81A80C..."), not as the simple
"4", "8", "0C" codes our writer emits. This writes every face's weight per slot to an .npz.

The decoder itself is `paintcodes.decode` (ONE implementation since 2026-12-02; this file used to
carry its own copy). The format is described there.
State 0 = unpainted (object's default filament); states 1..N = filament slots 1..N.
Children get equal weight (exact sub-triangle areas are not needed for region checks).

python scripts/orca_paint_decode.py project.3mf out.npz
  -> out.npz: v (object-local vertices), f, w (faces x 8 slot weights), split (bool per face)
Dominant slot per face: w.argmax(1).  Beware the build transform (tilt/placement) in 3D/3dmodel.model.
"""
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paintcodes  # noqa: E402

NS = 8          # columns written: states 0..6, and 7 = state 7 and above


def weights(code, ns=NS):
    """Weight per state for one code, folded to `ns` columns (the last column takes the rest)."""
    w = np.asarray(paintcodes.decode(code or ""))
    out = w[:ns].copy()
    out[ns - 1] += w[ns:].sum()
    return out


def decode_3mf(path):
    z = zipfile.ZipFile(path)
    name = [n for n in z.namelist() if n.startswith('3D/Objects/')][0]
    s = z.read(name).decode()
    vs = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s), dtype=float)
    # Attributes in ANY order: Orca writes `<triangle v1=.. v2=.. v3=.. paint_supports=.. paint_color=..>`, our
    # writer `<triangle paint_supports=.. v1=..>`. The old pattern needed v1 first and silently dropped the others
    # (12,548 of 1,326,266 faces on the couple groom, 2026-12-14).
    tags = re.findall(r'<triangle\s([^>]*?)/?>', s)
    f = np.empty((len(tags), 3), dtype=np.int64)
    codes = []
    for i, t in enumerate(tags):
        a = dict(re.findall(r'([\w:]+)="([^"]*)"', t))
        f[i] = int(a["v1"]), int(a["v2"]), int(a["v3"])
        codes.append(a.get("paint_color", ""))
    cache = {}
    for c in codes:
        if c not in cache:
            cache[c] = weights(c)
    W = np.array([cache[c] for c in codes])
    split = np.array([len(c) > 2 for c in codes])
    return vs, f, W, split, len(cache)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        sys.exit(__doc__)
    vs, f, W, split, n = decode_3mf(argv[0])
    np.savez_compressed(argv[1], v=vs, f=f, w=W, split=split)
    print(len(vs), len(f), 'distinct codes', n, 'subdivided faces', int(split.sum()))
    print('state totals', (W.sum(0) / len(f) * 100).round(2))


if __name__ == "__main__":
    main()
