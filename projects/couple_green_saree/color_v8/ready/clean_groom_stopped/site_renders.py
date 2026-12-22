"""Per-site close-ups of the owner's repaint: ours (groom_ss paint) | owner (his 17:45 save) | changed faces magenta,
lit filament colours, camera along the site's mean outward normal (+ a wider context tile).  -> ../../renders/clean_owner_sites_*.jpg"""
import json, sys, math
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1]))
import rv
d = np.load(H / "diff_in.npz"); WA, WB = d["WA"], d["WB"]
G = np.load(H.parent / "glasses/g_D.npz"); V = G["v"].astype(float); F = G["f"]; L0 = G["l"].astype(int)
B = d["V"] @ d["T_ours"][:3] + d["T_ours"][3]; zb = B[F].mean(1)[:, 2]
def labs(W):
    s = W.argmax(1); out = np.array([3, 4, 2, 0])[s]
    out[(s == 1) & (zb >= 129.63)] = 1
    return out
LA, LB = labs(WA), labs(WB)
np.save(H / "L_ours.npy", LA.astype(np.int16)); np.save(H / "L_owner.npy", LB.astype(np.int16))
print("ours vs g_D labels agree %.4f %%" % (100 * (LA == L0).mean()))
chg = np.load(H / "changed.npy"); LC = LA.copy(); LC[chg] = 8
sites = json.load(open(H / "sites.json"))
c = V[F].mean(1); nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
look = rv.Look(V, F, LA)
tiles = []
n_show = int(sys.argv[1]) if len(sys.argv) > 1 else 24
for i, s in enumerate(sites[:n_show]):
    m = chg[np.linalg.norm(c[chg] - np.array(s["work"]), axis=1) < max(1.5, 0.6 * np.linalg.norm(np.subtract(s["work_hi"], s["work_lo"])))]
    n = nrm[m].sum(0); n /= np.linalg.norm(n) + 1e-12
    yaw = math.degrees(math.atan2(-n[0], -n[1])); el = math.degrees(math.asin(np.clip(n[2], -1, 1)))
    ext = np.subtract(s["work_hi"], s["work_lo"]).max()
    half = max(2.0, 0.7 * ext + 1.0)
    for L, tag in ((LA, "ours"), (LB, "owner"), (LC, "changed")):
        look.set_labels(L)
        im = look.shot(s["work"], half, yaw, el, 300, mode="lit", ss=2)[0].convert("RGB")
        tiles.append(rv.label(im, f"#{i} {tag} {s['from']}>{s['to']} {s['area_mm2']}mm2 y{yaw:.0f} e{el:.0f}"))
    look.set_labels(LB)
    im = look.shot(s["work"], half * 3.5, yaw, el, 300, mode="lit", ss=2)[0].convert("RGB")
    tiles.append(rv.label(im, f"#{i} context owner"))
for k in range(0, len(tiles), 32):
    rv.grid(tiles[k:k + 32], 4).save(H.parents[1] / f"renders/clean_owner_sites_{k // 32}.jpg", quality=88)
print("sheets", (len(tiles) + 31) // 32)
