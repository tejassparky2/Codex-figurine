"""r1l checks: r1j READY final vs work/<who>_l.npz: open / non-manifold edges, bodies, old vertices bit-exact, cap,
glasses frame faces changed (must be 0), faces changed outside the feature boxes (split-only vs relabelled), label
change mm2 per box.  -> check/checks_l_<who>.json, work/<who>_l_wf.npz (working frame, for view_sawtooth).
usage: l4_checks.py who"""
import sys, json
import numpy as np
sys.path.insert(0, '.')
import k_common as kc
from k_common import hc
from k16_checks import edges, bodies  # noqa  (k16 runs its r1k3 checks at import: cheap, same outputs)

who = sys.argv[1]; TAG = sys.argv[2] if len(sys.argv) > 2 else "l"
z0 = kc.load_final(who); z1 = hc.load(who, kc.WORK / f"{who}_{TAG}.npz")
par = np.load(kc.WORK / f"{who}_{TAG}_parent.npy"); box = np.load(kc.WORK / f"{who}_{TAG}_box.npy")
m0 = kc.masks(who, z0)
F0, F1 = z0["f"].astype(np.int64), z1["f"].astype(np.int64); L0, L1 = z0["l"], z1["l"]
nv0 = len(z0["v"])
cnt = np.bincount(par, minlength=len(F0)); split = cnt != 1
relab = L1 != L0[par]
changed = split[par] | relab
A1 = hc.r1e.areas(z1["V"], F1)
fr = m0["frame"][par]
out_f = np.flatnonzero(changed & (box == 0))
BN = {10: "eye_R", 11: "eye_L", 20: "brow_R", 21: "brow_L", 4: "nath"}
o = dict(faces=[len(F0), len(F1)], verts=[nv0, len(z1["v"])], old_verts_identical=bool(np.array_equal(z0["v"], z1["v"][:nv0])),
         open_nonmanifold_before=edges(F0), open_nonmanifold_after=edges(F1), bodies=[int(bodies(F0)), int(bodies(F1))],
         cap_same=bool(np.array_equal(np.asarray(z1["cap"]).astype(bool), np.asarray(z0["cap"]).astype(bool)[par])),
         frame_faces_split=int((fr & split[par]).sum()), frame_faces_relabelled=int((fr & relab).sum()),
         faces_changed=int(changed.sum()), faces_changed_outside_boxes=int(len(out_f)),
         outside_relabelled=int(relab[out_f].sum()), outside_split_only_mm2=round(float(A1[out_f].sum()), 5),
         black_mm2=[round(float(hc.r1e.areas(z0["V"], F0)[L0 == 1].sum()), 3), round(float(A1[L1 == 1].sum()), 3)],
         white_mm2=[round(float(hc.r1e.areas(z0["V"], F0)[L0 == 2].sum()), 3), round(float(A1[L1 == 2].sum()), 3)])
for bid, nm in BN.items():
    mm = box == bid
    if not mm.any():
        continue
    lc = mm & relab
    o[nm] = dict(faces_changed=int((changed & mm).sum()), label_changed_mm2=round(float(A1[lc].sum()), 4),
                 **{f"to_{n}_mm2": round(float(A1[lc & (L1 == k)].sum()), 4) for k, n in ((0, "skin"), (1, "black"), (2, "white"), (3, "gold"))})
json.dump(o, open(kc.K / f"check/checks_{TAG}_{who}.json", "w"), indent=1)
np.savez(kc.WORK / f"{who}_{TAG}_wf.npz", v=z1["V"].astype(np.float32), f=z1["f"], l=z1["l"])
print(json.dumps(o))
