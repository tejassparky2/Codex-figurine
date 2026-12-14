"""color_v8 e2 (stage 2, row 1c): eye-white WINGS.  At yaw +-60/+-90 the sclera paint runs past the clay lid opening into
a pointed wing at the eye corners (the front-camera design maps grazing lid faces inside the 2D opening).  The sclera is
the surface of the EYEBALL: per eye, a sphere is fitted (least squares, 3 trimming rounds) to the white + iris faces near
the iris centre; white faces off that sphere by more than TOL mm (they lie on the lid / corner skin, not the ball) take the
label of their non-white neighbours (edge-length vote, repeated until stable: lid skin -> skin, lash -> black, so the
lash band runs on to the corner).  Iris faces are not touched.  usage: e2_wings.py in.npz out.npz [who ...]"""
import sys, json
from pathlib import Path
H0 = Path(__file__).resolve().parent
sys.path.insert(0, str(H0)); sys.path.insert(0, str(H0.parents[2] / "scripts"))
import numpy as np, v8, meshops, trimesh

GRAZE, LGRAZE, LASHR = 0.25, 0.45, 0.36
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]; WHO = sys.argv[3:] or ["groom", "bride"]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
c = V[F].mean(1); nrm, ar = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
hd = v8.heads(); rep = {}
FR = json.load(open(H0 / "work/frames.json"))   # eye_l_3d / eye_r_3d (iris centres on the mesh)


def fit_sphere(P, w):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P * P).sum(1)
    sw = np.sqrt(w)
    x, *_ = np.linalg.lstsq(A * sw[:, None], b * sw, rcond=None)
    ctr = x[:3]; r = np.sqrt(max(x[3] + ctr @ ctr, 1e-9)); return ctr, r


changed = np.zeros(len(F), bool)
for who in WHO:
    pid = 0 if who == "groom" else 1
    h = hd[who]; o = np.asarray(h["origin"]); R = np.asarray(h["right"]); U = np.asarray(h["up"]); N = np.asarray(h["normal"])
    for side in ("eye_l_3d", "eye_r_3d"):
        e = np.asarray(FR[who][side]); eu = (e - o) @ R
        near = (per == pid) & (np.linalg.norm(c - e, axis=1) < 3.2)
        # r2: the sphere fit was unstable (r 0.69-1.48 mm, 50-85 % of the white "off ball").  The wing faces are the
        # lid walls at the corners: inside the 2D opening but GRAZING to the front camera (n.N < GRAZE) or HIDDEN from it
        # (the first front ray hit is another face, farther than 0.03 mm).  Those whites take their neighbours' label.
        wh = near & (L == v8.WHITE)
        sub = np.flatnonzero(near | ((per == pid) & (np.linalg.norm(c - e, axis=1) < 6)))
        tm = trimesh.Trimesh(V, F[sub], process=False)
        wi = np.flatnonzero(wh)
        loc, ri, ti = tm.ray.intersects_location(c[wi] + N * 6, np.tile(-N, (len(wi), 1)), multiple_hits=False)
        hidden = np.ones(len(wi), bool)
        hidden[ri] = np.linalg.norm(loc - c[wi[ri]], axis=1) > 0.03
        graze = (nrm[wi] @ N) < GRAZE
        off = np.zeros(len(F), bool); off[wi[hidden | graze]] = True
        rep[f"{who}_{side}"] = {"white_mm2": round(float(ar[wh].sum()), 3), "hidden_mm2": round(float(ar[wi[hidden]].sum()), 3),
                                "grazing_mm2": round(float(ar[wi[graze & ~hidden]].sum()), 3), "off_faces": int(off.sum()),
                                "off_outer_mm2": round(float(ar[off & (np.sign(eu) * ((c - e) @ R) > 0)].sum()), 3)}
        changed |= off
# relabel the off-ball whites by their non-white neighbours (edge-length vote), repeated until stable
# r3: a grazing white with >= 2 white (kept) neighbours stays white (r2 left skin flecks inside the white at yaw 90)
nwh = np.zeros(len(F), int)
for (x, y) in ((fa, fb), (fb, fa)):
    m = changed[x] & (L[y] == v8.WHITE) & ~changed[y]
    np.add.at(nwh, x[m], 1)
changed &= nwh < 2
todo = changed.copy(); newL = L.copy()
for it in range(30):
    if not todo.any():
        break
    w = np.zeros((len(F), 8))
    for (x, y) in ((fa, fb), (fb, fa)):
        m = todo[x] & ~todo[y] & (newL[y] != v8.WHITE)
        np.add.at(w, (x[m], newL[y[m]]), EL[m])
    got = todo & (w.sum(1) > 0)
    newL[got] = np.argmax(w[got], 1); todo &= ~got
newL[todo] = v8.SKIN
for k in rep:
    pass
to = {v8.NAMES[i]: round(float(ar[changed & (newL == i)].sum()), 3) for i in np.unique(newL[changed])}
print(json.dumps(rep, indent=0)); print("white -> ", to)
L = newL
# step 2 (lash band on to the corner): from the side (yaw +-60..90) the sculpted upper-lash ridge shows as SKIN between
# the designed 0.40 mm band (front-facing) and the corner flick.  Skin faces on that ridge side = within LASHR mm (3D) of
# this eye's upper lash band, GRAZING to the front camera (n.N < LGRAZE: the front view does not change), on the upper
# lid (v above the eye centre - 0.15 mm), inside the eye's u span -> black + protect.  Grown in 3 rings of LASHR/3.
from scipy.spatial import cKDTree
lash_add = np.zeros(len(F), bool)
for who in WHO:
    pid = 0 if who == "groom" else 1
    h = hd[who]; o = np.asarray(h["origin"]); R = np.asarray(h["right"]); U = np.asarray(h["up"]); N = np.asarray(h["normal"])
    for side in ("eye_l_3d", "eye_r_3d"):
        e = np.asarray(FR[who][side]); du = (c - e) @ R; dv = (c - e) @ U
        near = (per == pid) & (np.linalg.norm(c - e, axis=1) < 3.2)
        wh = near & (L == v8.WHITE)
        if not wh.any():
            continue
        umin, umax = du[wh].min() - 0.35, du[wh].max() + 0.35
        band = near & (L == v8.BLACK) & prot & (dv > 0.05) & (du > umin) & (du < umax)
        cand = near & (L == v8.SKIN) & ((nrm @ N) < LGRAZE) & (dv > -0.15) & (du > umin) & (du < umax)
        cur = band.copy(); got = np.zeros(len(F), bool)
        for ring in range(3):
            t = cKDTree(c[cur]); d, _ = t.query(c[cand & ~got], distance_upper_bound=LASHR / 3)
            hit = np.flatnonzero(cand & ~got)[np.isfinite(d)]
            if not len(hit):
                break
            got[hit] = True; cur = cur | got
        lash_add |= got
        rep[f"{who}_{side}"]["lash_side_added_mm2"] = round(float(ar[got].sum()), 3)
L[lash_add] = v8.BLACK; prot[lash_add] = True
z["protect"] = prot
print("lash side added mm2:", round(float(ar[lash_add].sum()), 3))
z["l"] = L.astype(z["l"].dtype)
np.savez(OUT, **z)
json.dump({"eyes": rep, "white_to": to, "graze": GRAZE}, open(H0 / "work/e2.json", "w"), indent=1)
