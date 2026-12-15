"""r8: front invariance.  Label images (filament colour per pixel, rv face-id render) of the 3-part assembly r7 vs r8 at
yaw 0, +-35, +-60 (el 0 and 15); counts differing pixels overall and inside named boxes; counts the pixels of r8 faces
marked in optional masks (e.g. carved pot faces, part-1 skin).  usage: r8_diff.py S7 P7 POT7 S8 P8 POT8 OUT.json"""
import sys, json
import numpy as np
sys.path[:0] = ["tools", "../../../../scripts"]; import rv, pal
def asm(paths):
    V, F, L, src = [], [], [], []; off = 0
    for i, p in enumerate(paths):
        z = np.load(p); f = z["f"].astype(np.int64); V.append(z["v"]); F.append(f + off); L.append(z["l"].astype(np.int64)); src.append(np.full(len(f), i)); off += len(z["v"])
    return np.vstack(V), np.vstack(F), np.concatenate(L), np.concatenate(src)
A = asm(sys.argv[1:4]); B = asm(sys.argv[4:7]); out = sys.argv[7]
c = (A[0].min(0) + A[0].max(0)) / 2
la = rv.Look(A[0], A[1], A[2], pal.PREVIEW_HEX); lb = rv.Look(B[0], B[1], B[2], pal.PREVIEW_HEX)
zb = np.load(sys.argv[6]); carved = zb["carved"].astype(bool) if "carved" in zb.files else np.zeros(len(zb["f"]), bool)
pz = np.load(sys.argv[5]); pc = pz["v"][pz["f"].astype(np.int64)].mean(1)
p1skin = np.isin(pz["l"], [pal.SKIN, pal.RED]) & ~(pz["cap"].astype(bool) | pz["newcap"].astype(bool)) & (pc[:, 2] > 30)
n_s, n_p = int((B[3] == 0).sum()), int((B[3] == 1).sum())
rep = {}
for el in (0, 15):
    for yaw in (0, 35, -35, 60, -60):
        ia, _ = la.ids(c, 80, yaw, el, 900, 1300); ib, _ = lb.ids(c, 80, yaw, el, 900, 1300)
        ia = np.asarray(ia); ib = np.asarray(ib)
        ca = np.where(ia >= 0, A[2][np.clip(ia, 0, len(A[1]) - 1)], -1); cb = np.where(ib >= 0, B[2][np.clip(ib, 0, len(B[1]) - 1)], -1)
        diff = ca != cb
        ys, xs = np.nonzero(diff)
        ok = ib >= 0
        pot_c = ok & (B[3][np.clip(ib, 0, len(B[1]) - 1)] == 2); idx_pot = np.clip(ib - n_s - n_p, 0, len(carved) - 1)
        carved_px = int((pot_c & carved[idx_pot]).sum())
        p1_c = ok & (B[3][np.clip(ib, 0, len(B[1]) - 1)] == 1); idx_p1 = np.clip(ib - n_s, 0, len(p1skin) - 1)
        skin_px = int((p1_c & p1skin[idx_p1]).sum())
        rep[f"yaw{yaw}_el{el}"] = {"px_differ": int(diff.sum()), "diff_bbox_px": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                                   "carved_pot_px": carved_px, "part1_skin_red_px": skin_px}
        # split: pixels whose r8 surface point is below z 30 (seat rim / hem) vs above (loops, figure)
        zz = np.full(ib.shape, np.nan); okb = ib >= 0; cen = B[0][B[1][np.clip(ib[okb], 0, len(B[1]) - 1)]].mean(1); zz[okb] = cen[:, 2]
        up = diff & ~(zz < 30)
        yu, xu = np.nonzero(up)
        rep[f"yaw{yaw}_el{el}"]["px_differ_above_z30"] = int(up.sum())
        rep[f"yaw{yaw}_el{el}"]["above_z30_where_mm"] = np.round(B[0][B[1][np.clip(ib[up], 0, len(B[1]) - 1)]].mean(1)[:: max(1, int(up.sum()) // 5)], 1).tolist()[:5] if up.any() else []
        rep[f"yaw{yaw}_el{el}"]["above_z30_r7_r8_colours"] = sorted({(pal.NAMES[a_] if a_ >= 0 else "bg") + ">" + (pal.NAMES[b_] if b_ >= 0 else "bg") for a_, b_ in zip(ca[up][:2000], cb[up][:2000])}) if up.any() else []
        if el == 0 and yaw == 0: np.save(out.replace(".json", "_diff0.npy"), diff)
print(json.dumps(rep)); json.dump(rep, open(out, "w"), indent=1)
