"""Join check + customer hero for couple_green_saree (groom r1e + bride r1f), both parts in the working frame.
1. glue caps: distance from each part's seam cap to the other part's cap (should be ~0), cap areas
2. overlap/gap near the seam: her vertices within 1.5 mm of him, signed distance to his surface (inside = negative)
3. renders: joined hero front (lit + flat, filament colours, plain sweep), 4-side joined turnaround, seam close-ups
usage: joint_hero.py groom.npz bride.npz outdir"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "color_r1d"))
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import r1d, rv
import trimesh

g, b, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
G, B = r1d.load(g, "groom"), r1d.load(b, "bride")


def area(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


rep = {}
zmin = min(G["V"][:, 2].min(), B["V"][:, 2].min())
caps = {}
for k, Z in (("groom", G), ("bride", B)):
    c = Z["V"][Z["f"]].mean(1); m = Z["cap"] & (c[:, 2] > zmin + 1.5)          # seam caps, not the soles
    caps[k] = (Z, m, c)
    rep[f"{k}_seam_cap_mm2"] = round(float(area(Z["V"], Z["f"][m]).sum()), 1)
    rep[f"{k}_sole_cap_mm2"] = round(float(area(Z["V"], Z["f"][Z["cap"] & ~m]).sum()), 1)
# cap-to-cap distance (point to the other part's cap triangles)
for a, bb in (("bride", "groom"), ("groom", "bride")):
    Za, ma, ca = caps[a]; Zb, mb, _ = caps[bb]
    tm = trimesh.Trimesh(Zb["V"], Zb["f"][mb], process=False)
    pts = ca[ma]
    if len(pts) > 40000:
        pts = pts[np.random.default_rng(0).choice(len(pts), 40000, replace=False)]
    _, d, _ = trimesh.proximity.closest_point(tm, pts)
    rep[f"{a}_cap_to_{bb}_cap_mm"] = {"median": round(float(np.median(d)), 4), "p95": round(float(np.percentile(d, 95)), 4),
                                      "max": round(float(d.max()), 4), "share_under_0.05": round(float((d < 0.05).mean()), 4)}
# overlap / gap: her non-cap vertices near him
tg = trimesh.Trimesh(G["V"], G["f"], process=False)
kd = cKDTree(G["V"]); dn, _ = kd.query(B["V"], distance_upper_bound=1.5)
capv = np.zeros(len(B["V"]), bool); capv[np.unique(B["f"][B["cap"]])] = True
near = np.where(np.isfinite(dn) & ~capv)[0]
sel = near if len(near) < 60000 else np.random.default_rng(1).choice(near, 60000, replace=False)
sd = trimesh.proximity.signed_distance(tg, B["V"][sel])   # positive = inside him (trimesh convention)
rep["bride_verts_near_groom"] = int(len(near))
rep["bride_inside_groom_over_0.05mm"] = int((sd > 0.05).sum())
rep["max_penetration_mm"] = round(float(max(sd.max(), 0)), 3)
pin = B["V"][sel][sd > 0.05]
rep["penetration_points_sample"] = np.round(pin[:10], 2).tolist()
json.dump(rep, open(os.path.join(out, "joint.json"), "w"), indent=1); print(json.dumps(rep, indent=1))

# joined meshes
V = np.vstack([G["V"], B["V"]]); F = np.vstack([G["f"], B["f"] + len(G["V"])]); L = np.concatenate([G["l"], B["l"]])
lk = rv.Look(V, F, L)
lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
for mode in ("lit", "flat"):
    im, _ = lk.shot(c, half, 0, 0, 1400, mode=mode, Hh=2000, ss=3)
    im.save(os.path.join(out, f"hero_front_{mode}.png"))
rv.turnaround(lk, yaws=(0, 90, 180, 270), W=700, Hh=1300, mode="lit", title="joined ").save(os.path.join(out, "turn_joined_lit.png"))
# seam close-ups: parts in two debug colours (grey him, blue her) and in filament colours
Lp = np.concatenate([np.full(len(G["l"]), 6, np.int16), np.full(len(B["l"]), 7, np.int16)])
cc = np.vstack([caps["groom"][2][caps["groom"][1]]])
from scipy.cluster.vq import kmeans2
cent, lab = kmeans2(cc, 3, seed=0, minit='++')
tiles = []
for ci in range(3):
    p = cent[ci]; ext = cc[lab == ci]; h = float(np.ptp(ext, 0).max()) / 2 + 6
    for y in (0, 45, -45, 180):
        lk.set_labels(L); a, _ = lk.shot(p, h, y, 0, 420, mode="lit")
        lk.set_labels(Lp); b2, _ = lk.shot(p, h, y, 0, 420, mode="lit")
        tiles += [rv.label(a, f"seam{ci} y{y}"), rv.label(b2, f"parts seam{ci} y{y}")]
rv.grid(tiles, 8).save(os.path.join(out, "seam_closeups.png"))
print("done")
