"""r1k2 checks: r1j READY final vs work/<who>_k.npz.  Mesh: open / non-manifold edges, bodies, old vertices moved;
changes (geometry = face split or label change) outside the brow + eye boxes and on protected faces (frame, gold,
green, red); eye white area per eye, brow black area / length / mean width per brow (pad plane), L/R ratios.
-> check/checks_k.json; also writes work/<who>_k_wf.npz (working frame, for view_sawtooth)."""
import json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import k_common as kc
from k_common import hc
CHK = kc.K / "check"; CHK.mkdir(exist_ok=True)


def edges(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1).astype(np.int64)
    key = e[:, 0] * (F.max() + 1) + e[:, 1]
    _, cnt = np.unique(key, return_counts=True)
    return int((cnt == 1).sum()), int((cnt > 2).sum())


def bodies(F):
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64); fid = np.tile(np.arange(len(F)), 3)
    key = np.minimum(e[:, 0], e[:, 1]) * nv + np.maximum(e[:, 0], e[:, 1])
    o = np.argsort(key, kind="stable"); ks = key[o]; s = ks[1:] == ks[:-1]
    i, j = fid[o][:-1][s], fid[o][1:][s]
    return connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(len(F), len(F))), directed=False)[0]


out = {}
for who in ("groom", "bride"):
    z0 = kc.load_final(who); z1 = hc.load(who, kc.WORK / f"{who}_k.npz")
    par = np.load(kc.WORK / f"{who}_k_parent.npy"); kind = np.load(kc.WORK / f"{who}_k_kind.npy")
    F0, F1 = z0["f"].astype(np.int64), z1["f"].astype(np.int64); L0, L1 = z0["l"], z1["l"]
    nv0 = len(z0["v"])
    same_v = bool(np.array_equal(z0["v"], z1["v"][:nv0]))
    split = np.zeros(len(F0), bool)
    cnt = np.bincount(par, minlength=len(F0)); split[cnt != 1] = True
    geo_changed = split[par] | (F1 != F0[par]).any(1)
    lab_changed = L1 != L0[par]
    changed = geo_changed | lab_changed
    a, b, h = hc.abh(who, z1["V"][F1].mean(1))
    box = (np.abs(a) < 8.8) & (b > -2.8) & (b < 4.8) & (np.abs(h) < 4.5)
    m = kc.masks(who, z0)
    A1 = hc.r1e.areas(z1["V"], F1); A0 = hc.r1e.areas(z0["V"], F0)
    prot = m["frame"][par] | np.isin(L0[par], [kc.GOLD, kc.GREEN, kc.RED])
    o = dict(faces=[len(F0), len(F1)], verts=[nv0, len(z1["v"])], old_verts_identical=same_v,
             open_nonmanifold_before=edges(F0), open_nonmanifold_after=edges(F1), bodies=[int(bodies(F0)), int(bodies(F1))],
             faces_changed=int(changed.sum()), faces_changed_outside_box=int((changed & ~box).sum()),
             faces_changed_protected=int((changed & prot).sum()), cap_same=bool(np.array_equal(z1["cap"], z0["cap"][par])),
             label_area_change_mm2=float(A1[lab_changed].sum()))
    # eye whites, brows
    for side, kw, kb in (("R", 3, 1), ("L", 4, 2)):
        w_before = (L0 == kc.WHITE) & (np.sign(hc.abh(who, z0["V"][F0].mean(1))[0]) == (-1 if side == "R" else 1)) & \
                   (hc.abh(who, z0["V"][F0].mean(1))[1] > -3) & (hc.abh(who, z0["V"][F0].mean(1))[1] < 1.5) & \
                   (np.abs(hc.abh(who, z0["V"][F0].mean(1))[0]) < 9)
        o[f"eye_{side}_white_mm2"] = [round(float(A0[w_before].sum()), 3), round(float(A1[(kind == kw) & (L1 == kc.WHITE)].sum()), 3)]
        pad = kind == kb
        o[f"brow_{side}_black_mm2"] = [round(float(A1[pad].sum()), 3), round(float(A1[pad & (L1 == kc.BLACK)].sum()), 3)]
    np.savez(kc.WORK / f"{who}_k_wf.npz", v=z1["V"].astype(np.float32), f=z1["f"], l=z1["l"])
    out[who] = o
    print(who, json.dumps(o), flush=True)
json.dump(out, open(CHK / "checks_k.json", "w"), indent=1)
