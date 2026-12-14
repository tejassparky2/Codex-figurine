"""owner_paint_truth.py: turn the owner's hand-painted Orca project into ground truth for wrong_colour.py.

The owner opens our READY 3MF, brushes the faults in Orca and saves.  Same triangles as our npz (checked), so every
face whose dominant filament changed is a TRUE fault on our build.  Filament state -> label mapping is learnt from
the faces he did not touch (majority co-occurrence); a state shared by two labels (a head swap at a pause: green below,
black above) is resolved per face by the nearest face of our build carrying one of those labels.

usage: python scripts/qa/owner_paint_truth.py OWNER.3mf OURS.npz AFTER.npz
  AFTER.npz = OURS with l = the owner's labels (+ `owner_split` = faces he brush-split) -> wrong_colour.py --truth-after
"""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import orca_paint_decode as OPD  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3:
        sys.exit(__doc__)
    v, f, W, split, _ = OPD.decode_3mf(argv[0])
    z = dict(np.load(argv[1]))
    F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    if len(f) != len(F) or not np.array_equal(f, F):
        sys.exit(f"faces differ: owner {len(f)} vs ours {len(F)} (not the same build)")
    S = W.argmax(1)
    C = z["v"][F].mean(1)
    nl = int(L.max()) + 1
    # label -> its majority state (the owner changes few faces, so each label's majority is our export's state)
    co = np.zeros((nl, W.shape[1]))
    np.add.at(co, (L, S), 1)
    cand = {}
    for k in range(nl):
        if co[k].sum():
            cand.setdefault(int(co[k].argmax()), []).append(k)
    # a state no label holds (the owner picked the default filament's slot explicitly): same filament as state 0
    # when that slot is the object's default extruder (model_settings.config), else unknown -> left as our label
    import re
    import zipfile
    ext = 1
    try:
        ms = zipfile.ZipFile(argv[0]).read("Metadata/model_settings.config").decode()
        ext = int(re.search(r'key="extruder" value="(\d+)"', ms).group(1))
    except Exception:
        pass
    for s in range(1, W.shape[1]):
        if s not in cand and (S == s).any() and s == ext and 0 in cand:
            cand[s] = cand[0]
    print("state -> labels", cand)
    LW = np.zeros((len(F), nl))
    for s, labs in cand.items():
        if len(labs) == 1:
            LW[:, labs[0]] += W[:, s]
            continue
        own = np.isin(L, labs)
        lab_s = L.copy()
        need = np.flatnonzero(~own & (W[:, s] > 0))
        if len(need):
            _, j = cKDTree(C[own]).query(C[need]); lab_s[need] = L[own][j]
        m = W[:, s] > 0
        np.add.at(LW, (np.flatnonzero(m), lab_s[m]), W[m, s])
    LO = LW.argmax(1)
    ch = LO != L
    print(f"faces changed {ch.sum()} of {len(F)}, split by the brush {int(split.sum())}")
    z["l"] = LO.astype(z["l"].dtype); z["owner_split"] = split
    np.savez_compressed(argv[2], **z)
    print("wrote", argv[2])


if __name__ == "__main__":
    main()
