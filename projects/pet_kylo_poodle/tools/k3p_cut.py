"""Kylo s3, OUR PIXAR EYES (RULES 4.9; owner 2026-12-11 "Use our pixar eyes").
Face frame from the two eyeball axes (forward = their mean, right = viewer-left eye -> viewer-right eye, up = rest).
White = the sculpted opening (eyeball patch, work/ball.npy).  Opening traced in the face frame (front-facing ball
triangles rasterised at 50 px/mm).  ONE iris radius for both eyes = 0.52 x the smaller opening height at the iris
column, each iris centred in its own opening (same fraction -> same gaze = the head direction).  Catchlight on the
art's side (upper RIGHT in both eyes) at +0.42R right / +0.42R up, radius 0.30 R.  Black upper lash = LASH_OUT on
the lid + INNER on the ball along the UPPER arc (corner to corner); lower arc: no line, the INNER band goes to the
coat so the white edge is a smooth offset of the jagged ball edge.  All cuts conforming (pipeline/conforming_cut).
in: intake/mesh.npz, work/lab_s2.npy, work/ball.npy, work/eyes.json  ->  work/final_s3.npz, work/pixar_eyes.json"""
import json, sys, numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage
from PIL import Image, ImageDraw
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/scripts"); sys.path.insert(0, r"C:/Users/tejas/Documents/figurines")
import decal_refine, meshops
from pipeline import conforming_cut as CC
GAZE_OVER = 0.25   # owner 2026-12-11 "make it look same side as art eyes": iris pushed to the SCREEN-RIGHT edge of both openings (art), overlapping it by this much
SR = -1.0          # screen right = -face-frame X (rv/front camera: screen right = world +x; face X runs the other way). CHECKED on a render.
SMOOTH = 0.30; INNER2 = 0.30; EDGE_OUT = 0.05; SLIVER = 0.45
LASH = False   # owner 2026-12-11 'Clear black anything after that outline': no lash, the only black is the iris circle   # opening outline: 2D mask blurred (sigma mm) + 0.30 mm inside = the white edge
LASH_SIDE = 0.85; TAPER = 0.30   # lash full width up to 0.55 R screen-left of the iris centre, tapering to 0 at 0.85 R
LASH_OUT = 0.30; INNER = 0.25; K_IRIS = 0.48;   # owner 2026-12-11 'iris don't seems like right round': 0.52 needed a 0.9 mm side clip to show the art's crescent (flat side); 0.48 + 0.25 clip keeps it round, still touching both lids
K_CATCH = 0.30; OFF = 0.42; PPM = 50
z = np.load("intake/mesh.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
lab = np.load("work/lab_s2.npy").astype(np.int64); E = json.load(open("work/eyes.json")); ball = np.load("work/ball2.npy")   # k2b_ball: grown to the sculpted opening
nrm, area = meshops.face_normals_areas(V, F); C = V[F].mean(1)
names = ["viewer_left", "viewer_right"]
# which eye each ball face belongs to
ic = np.array([E[n]["iris_c"] for n in names]); own = np.argmin(np.linalg.norm(C[:, None] - ic[None], axis=2), 1)
cen = np.array([(area[ball & (own == k), None] * C[ball & (own == k)]).sum(0) / area[ball & (own == k)].sum() for k in range(2)])
fwd = np.array(E[names[0]]["axis"]) + np.array(E[names[1]]["axis"]); fwd /= np.linalg.norm(fwd)
rgt = cen[1] - cen[0]; rgt -= fwd * (rgt @ fwd); rgt /= np.linalg.norm(rgt)
up = np.cross(fwd, rgt); up = up if up[2] > 0 else -up
o = cen.mean(0)
def XY(P): d = np.atleast_2d(P) - o; return np.c_[d @ rgt, d @ up]
print("face frame fwd", fwd.round(3), "right", rgt.round(3), "up", up.round(3), " fwd.right %.3f" % (fwd @ rgt))
# opening per eye, traced in the face frame
info = {}
for k, n in enumerate(names):
    fi = np.where(ball & (own == k) & (nrm @ fwd > 0.05))[0]
    P = XY(V[F[fi]].reshape(-1, 3)).reshape(-1, 3, 2)
    lo = P.reshape(-1, 2).min(0) - 1; hi = P.reshape(-1, 2).max(0) + 1
    Wd, Ht = ((hi - lo) * PPM).astype(int) + 1
    im = Image.new("L", (Wd, Ht), 0); dr = ImageDraw.Draw(im)
    for t in P:
        q = (t - lo) * PPM; dr.polygon([(x, Ht - 1 - y) for x, y in q], fill=255)
    M = ndimage.binary_fill_holes(np.asarray(im) > 0)
    Ms = ndimage.gaussian_filter(M.astype(float), SMOOTH * PPM) > 0.5
    sdf = (ndimage.distance_transform_edt(Ms) - ndimage.distance_transform_edt(~Ms)) / PPM
    ys, xs = np.nonzero(M); cx = xs.mean()
    col = M[:, int(round(cx))]; rows = np.nonzero(col)[0]
    h = (rows.max() - rows.min() + 1) / PPM; cy = (rows.max() + rows.min()) / 2
    w = (xs.max() - xs.min() + 1) / PPM
    c2 = lo + np.array([cx, Ht - 1 - cy]) / PPM
    info[n] = dict(c2=c2, h=h, w=w, mask=M, lo=lo, Ht=Ht, sdf=sdf)
    print(n, "opening w %.2f x h %.2f mm (at the iris column), centre (%.2f, %.2f)" % (w, h, *c2))
R = K_IRIS * min(info[n]["h"] for n in names)
print("iris radius %.2f mm (K_IRIS x %.2f), catchlight r %.2f mm" % (R, min(info[n]["h"] for n in names), K_CATCH * R))
for n in names:
    I = info[n]; M = I["mask"]; row = int(round(I["Ht"] - 1 - (I["c2"][1] - I["lo"][1]) * PPM))
    inner = np.nonzero(I["sdf"][row] > INNER2)[0]
    xe = I["lo"][0] + (inner.min() if SR < 0 else inner.max()) / PPM
    I["c2"] = np.array([xe - SR * (R - GAZE_OVER), I["c2"][1]])
    print(n, "iris centre moved to screen-right: x %.2f (white edge %.2f)" % (I["c2"][0], xe))
for n in names:
    info[n]["hc2"] = info[n]["c2"] + OFF * R * np.array([SR, 1.0])
# refine the balls once (conforming)
par = np.arange(len(F))
V2, F2, l2, p2 = decal_refine.refine(V, F, lab, par, ball.copy())
V2 = np.asarray(V2, float); F2 = np.asarray(F2, np.int64); l2 = np.asarray(l2); p2 = np.asarray(p2)
ballf = ball[p2]; ownf = own[p2]
print("refined:", len(F), "->", len(F2))
arrs = [l2, p2, ballf.astype(np.int8), ownf.astype(np.int8)]
def ballverts(F2, arrs, k):
    m = np.zeros(len(V2), bool); m[F2[(arrs[2] == 1) & (arrs[3] == k)].ravel()] = True; return m
for key in ("iris", "catch"):
    s = np.full(len(V2), np.nan)
    for k, n in enumerate(names):
        m = ballverts(F2, arrs, k)
        c = info[n]["c2"] if key == "iris" else info[n]["hc2"]; r = R if key == "iris" else K_CATCH * R
        s[m] = np.linalg.norm(XY(V2[m]) - c, axis=1) - r
    V2, F2, arrs, ncut = CC.split(V2, F2, s, arrs); print("cut", key, ncut)
# ball boundary vertices, tagged upper/lower arc (above/below the corner-to-corner line in the face frame)
bf = arrs[2] == 1
a = meshops.face_adjacency(F2, len(V2)); ei, ej = a[0], a[1]
x = bf[ei] != bf[ej]
bverts = np.unique(np.intersect1d(F2[ei[x]].ravel(), F2[ej[x]].ravel()))
bown = np.argmin(np.linalg.norm(V2[bverts][:, None] - cen[None], axis=2), 1)
upper = np.zeros(len(bverts), bool); ab = np.zeros(len(bverts), bool); lw = np.zeros(len(bverts)); corners = {}
for k, n in enumerate(names):
    q = XY(V2[bverts[bown == k]]); i0, i1 = q[:, 0].argmin(), q[:, 0].argmax()
    a0, a1 = q[i0], q[i1]; t = (q[:, 0] - a0[0]) / (a1[0] - a0[0]); yl = a0[1] + t * (a1[1] - a0[1])
    # owner 2026-12-11 "Clean that back line on side with white": the lash stops where the white crescent starts
    # (screen-left of the iris), so it only runs over the iris; no black down the crescent side
    wv = np.clip((SR * (q[:, 0] - info[n]["c2"][0]) + LASH_SIDE * R) / (TAPER * R), 0, 1)   # lash width taper
    above = q[:, 1] > yl
    ab[np.where(bown == k)[0]] = above; upper[np.where(bown == k)[0]] = above & (wv > 0); lw[np.where(bown == k)[0]] = np.where(above, wv, 0)
    corners[n] = [a0.tolist(), a1.tolist()]
if not LASH: upper[:] = False; lw[:] = 0
tree = cKDTree(V2[bverts])
inb = np.zeros(len(V2), bool); inb[F2[bf].ravel()] = True
s = np.full(len(V2), np.nan)
zone = np.zeros(len(V2), bool)
for c in cen: zone |= np.linalg.norm(V2 - c, axis=1) < 9
m = zone & ~inb; d, j = tree.query(V2[m]); s[m] = np.where(upper[j], d - LASH_OUT, np.nan)
V2, F2, arrs, ncut = CC.split(V2, F2, s, arrs); print("cut lash outer", ncut)
from scipy.ndimage import map_coordinates
def sdf_at(P, n):
    I = info[n]; q = XY(P); px = (q[:, 0] - I["lo"][0]) * PPM; py = I["Ht"] - 1 - (q[:, 1] - I["lo"][1]) * PPM
    return map_coordinates(I["sdf"], [py, px], order=1, mode="constant", cval=-5.0)
s = np.full(len(V2), np.nan)
for k, n in enumerate(names):
    m = ballverts(F2, arrs, k); s[m] = sdf_at(V2[m], n) - INNER2
V2, F2, arrs, ncut = CC.split(V2, F2, s, arrs); print("cut white edge (2D smoothed opening)", ncut)
s = np.full(len(V2), np.nan)
for k, n in enumerate(names):
    m = ballverts(F2, arrs, k); s[m] = sdf_at(V2[m], n) - EDGE_OUT
V2, F2, arrs, ncut = CC.split(V2, F2, s, arrs); print("cut crescent outer edge (smoothed opening)", ncut)
l3, p3, b3, o3 = arrs; b3 = b3 == 1
Cf = V2[F2].mean(1); L = l3.copy(); Q = XY(Cf)
zf = np.zeros(len(F2), bool)
for c in cen: zf |= np.linalg.norm(Cf - c, axis=1) < 9
for k, n in enumerate(names):
    bb = b3 & (o3 == k)
    L[bb] = 2
    L[bb & (np.linalg.norm(Q - info[n]["c2"], axis=1) < R)] = 1
    # thin white (< SLIVER mm) between the iris and the lids, away from the crescent -> coat (unprintable hairline)
    rr = np.linalg.norm(Q - info[n]["c2"], axis=1) - R
    # (owner 2026-12-11 "clear black replace with white not with copper": the eye white goes all round the iris; no sliver rule)
    L[bb & (np.linalg.norm(Q - info[n]["hc2"], axis=1) < K_CATCH * R)] = 2
bi = np.where(b3)[0]; band = np.zeros(len(bi), bool)
for k, n in enumerate(names):
    m = o3[bi] == k; band[m] = sdf_at(Cf[bi[m]], n) < INNER2
_, jb = tree.query(Cf[bi])
sd = np.zeros(len(bi))
for k, n in enumerate(names):
    m = o3[bi] == k; sd[m] = sdf_at(Cf[bi[m]], n)
blk = band & upper[jb] & (sd < INNER2 * lw[jb])
L[bi[blk]] = 1          # upper arc: lash (tapered at the crescent end)
band = band & ~blk
# crescent side (screen-left of the iris): WHITE out to the sculpted opening (owner 2026-12-11 circles: no brown or
# black strip beside the white); under the iris: coat (smooth edge, no line)
side = np.zeros(len(bi), bool)
for k, n in enumerate(names):
    m = o3[bi] == k; lim = np.where(ab[jb[m]], LASH_SIDE - TAPER, LASH_SIDE) * R   # top: white under the fading lash too
    side[m] = SR * (Q[bi[m], 0] - info[n]["c2"][0]) < -lim
# whole opening: keep the white / iris labels out to the smoothed socket outline; only the last EDGE_OUT -> lid colour
L[bi[band & (sd <= EDGE_OUT)]] = 0
idx = np.where(zf & ~b3)[0]; dd, jj = tree.query(Cf[idx])
lash = (dd < LASH_OUT * lw[jj]) & upper[jj]
L[idx[lash]] = 1
L[idx[~lash & np.isin(L[idx], [1, 2])]] = 0     # old rim / stray eye paint on the lids -> coat
print("open edges", meshops.open_edge_count(F2, len(V2)), "faces", len(F2))
np.savez("work/final_s3.npz", v=V2.astype(np.float32), f=F2.astype(np.int32), l=L.astype(np.int8), parent=p3.astype(np.int32))
json.dump(dict(fwd=fwd.tolist(), right=rgt.tolist(), up=up.tolist(), o=o.tolist(), iris_r=R, catch_r=K_CATCH * R,
               lash_out=LASH_OUT, inner=INNER, corners=corners,
               sr=SR, eyes={n: dict(c2=info[n]["c2"].tolist(), hc2=info[n]["hc2"].tolist(), h=info[n]["h"], w=info[n]["w"]) for n in names}),
          open("work/pixar_eyes.json", "w"), indent=1)
