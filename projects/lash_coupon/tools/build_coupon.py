"""Lash / dot colour test coupon for the Snapmaker U1 (owner OK 2026-12-14: "Yes make coupon will print after I woke").

Builds a flat-lying coupon (plate 2 mm + two curved bodies) and paints it with EXACT conforming cuts: every colour edge
is a level set of a smooth analytic field (signed distance across / along each band, distance to a dot centre, signed
distance to an eye opening), split through the triangles (contour-split style: shared cut points, watertight, no
sawtooth). Each band edge gets its own split pass so the |s| kink at a band centreline never meets an edge.

Viewer frame (u right, v up) = model (x, y) = (-u, -v): with the -45 deg X tilt of tilt_project.py, +v is UP in the
print (the face-up direction of a tilted figurine), so rows at +v are near-flat in the print and rows at -v are steep.

Labels 0 skin, 1 black, 2 white.  Writes:
  models/coupon.npz          v (mm, z up, on z=0), f, l
  models/coupon_layout.json  every feature: id, kind, width, row, direction, print slope, centreline (model mm)
usage: build_coupon.py OUT_DIR [--grid 0.125]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--grid", type=float, default=0.125)
A = ap.parse_args()
OUT = Path(A.out); OUT.mkdir(parents=True, exist_ok=True)
T0 = time.time()

# ---------------------------------------------------------------- layout (viewer frame u right, v up, mm)
PLATE_T = 2.0
# v2 (compact, 2026-12-14): v1 was 94 x 36 mm -> 2 h 51 min, 34 g (supports 12.5 m + prime tower 5.6 m of filament)
CU, CR, CH, CHALF, CEND = -14.0, 12.0, 8.0, 19.5, 3.5    # cylinder body: centre u, radius, height, flat half, end drop
FU, FV, FAU, FAV, FH, FALPHA = CU + CHALF + CEND + 1.0 + 10.5, 0.0, 10.5, 9.0, 6.5, np.radians(65)   # face dome
U0, U1 = CU - CHALF - CEND - 4.4, FU + FAU + 1.0       # plate (row letters on the left strip)
V0, V1 = -12.3, 12.3
WIDTHS = [0.35, 0.40, 0.425, 0.45, 0.50, 0.60]
ROWS = [("A", +40.0, "black"), ("B", +20.0, "white"), ("C", 0.0, "black"), ("D", -20.0, "white"), ("E", -40.0, "black")]
H_LEN, H_PITCH, H_START = 2.6, 3.8, -19.0           # horizontal segments (local u = u - CU)
V_HALF, V_PITCH, V_START = 1.0, 2.6, 4.6            # vertical segments: half length on the surface
MARGIN = 0.6                                        # black margin round a white band
EYES = [dict(side="L", du=-4.3, lash=0.425, catch=0.75), dict(side="R", du=+4.3, lash=0.50, catch=0.50)]
EYE_DV, EYE_AU, EYE_AV, SOCKET, IRIS_R = 1.0, 2.5, 1.6, 0.45, 1.3
DOT_DU = [-6.5, -3.9, -1.3, 1.3, 3.9, 6.5]
DOT_KIND = [("black", 0.5), ("black", 0.75), ("black", 1.0), ("white", 0.5), ("white", 0.75), ("white", 1.0)]
DOT_ROWS = [("forehead", 5.6), ("cheek", -4.6)]
WDISC_R = 1.0                                        # black disc round a white dot
TILT = np.radians(-45.0)
c_, s_ = np.cos(TILT), np.sin(TILT)
RT = np.array([[1, 0, 0], [0, c_, s_], [0, -s_, c_]])   # tilt_project.py: p' = p @ RT


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- labels raster (black paint + 0.3 mm raised)
PPM = 40.0
W_IMG, H_IMG = int((U1 - U0) * PPM), int((V1 - V0) * PPM)
img = Image.new("L", (W_IMG, H_IMG), 0)
dr = ImageDraw.Draw(img)


def put_text(txt, u, v, h=2.8):
    f = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", 10)
    f = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", max(8, int(round(10 * h * PPM / max(1, f.getbbox("8")[3] - f.getbbox("8")[1])))))
    bb = dr.textbbox((0, 0), txt, font=f)
    cx, cy = (u - U0) * PPM, (V1 - v) * PPM                # image row grows downwards = -v
    dr.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), txt, fill=255, font=f)


LABEL_V = CR * np.sin(np.radians(56.0))     # column digits painted on the upper flank of the cylinder (no relief)
for i in range(6):
    put_text(str(i + 1), CU + H_START + H_PITCH * i + H_LEN / 2, LABEL_V, 1.9)
    put_text(str(i + 1), CU + V_START + V_PITCH * i, LABEL_V, 1.9)
for name, phi, _ in ROWS:
    put_text(name, U0 + 2.2, CR * np.sin(np.radians(phi)), 2.6)
mask = np.asarray(img) > 127
sdf_img = (distance_transform_edt(~mask) - distance_transform_edt(mask)) / PPM     # mm, negative inside


def text_sdf(u, v):
    u = np.atleast_1d(np.asarray(u, float)); v = np.atleast_1d(np.asarray(v, float))
    r = (V1 - v) * PPM; cc = (u - U0) * PPM
    return map_coordinates(sdf_img, [r, cc], order=1, mode="nearest")


# ---------------------------------------------------------------- surface height (above z = 0)
def eye_e(u, v, eye):
    return np.sqrt(((u - FU - eye["du"]) / EYE_AU) ** 2 + ((v - FV - EYE_DV) / EYE_AV) ** 2)


def height(u, v):
    u = np.asarray(u, float); v = np.asarray(v, float)
    # cylinder, axis along u, cross-section circle R centred CH - R above the plate top; cos drop at the ends
    cyl = np.sqrt(np.maximum(CR * CR - v * v, 0)) - (CR - CH)
    ue = np.clip((np.abs(u - CU) - CHALF) / CEND, 0, 1)
    cyl = np.maximum(cyl, 0) * np.cos(ue * np.pi / 2)
    # face dome: sphere-cap profile on the elliptical radius
    rho = np.sqrt(((u - FU) / FAU) ** 2 + ((v - FV) / FAV) ** 2)
    sa = np.sin(FALPHA); ca = np.cos(FALPHA)
    face = FH * (np.sqrt(np.maximum(1 - (np.minimum(rho, 1) * sa) ** 2, 0)) - ca) / (1 - ca)
    face = np.where(rho < 1, np.maximum(face, 0), 0)
    for eye in EYES:
        e = eye_e(u, v, eye)
        face = face - np.where(e < 1, SOCKET * (1 - e * e), 0)
    body = np.maximum(np.maximum(cyl, face), 0)
    emb = np.where(body > 0, 0.0, 0.3 * smoothstep(0.1, -0.1, text_sdf(u, v)))    # relief only on the plate
    return PLATE_T + body + emb


def to_xyz(u, v):
    u = np.atleast_1d(np.asarray(u, float)); v = np.atleast_1d(np.asarray(v, float))
    return np.stack([-u, -v, height(u, v)], -1)


def normal_uv(u, v, h=1e-3):
    p = to_xyz(u, v)
    pu = (to_xyz(u + h, v) - to_xyz(u - h, v)); pv = (to_xyz(u, v + h) - to_xyz(u, v - h))
    n = np.cross(pu, pv)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    n *= np.sign(n[..., 2:3])
    return p, n


def print_slope(n):
    """angle of the surface normal from +Z in the print (after the -45 deg tilt), degrees"""
    return np.degrees(np.arccos(np.clip((n @ RT)[..., 2], -1, 1)))


# ---------------------------------------------------------------- mesh: grid top + walls + fan bottom
g = A.grid
nu = int(round((U1 - U0) / g)) + 1; nv = int(round((V1 - V0) / g)) + 1
uu = np.linspace(U0, U1, nu); vv = np.linspace(V0, V1, nv)
UG, VG = np.meshgrid(uu, vv, indexing="ij")
top = to_xyz(UG.ravel(), VG.ravel())
idx = np.arange(nu * nv).reshape(nu, nv)
a_, b_, c2, d_ = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
Ftop = np.r_[np.stack([a_, b_, c2], 1), np.stack([a_, c2, d_], 1)]
# orientation: normal must point +z
pv_ = top[Ftop]; nz = np.cross(pv_[:, 1] - pv_[:, 0], pv_[:, 2] - pv_[:, 0])[:, 2]
Ftop[nz < 0] = Ftop[nz < 0][:, ::-1]
ring = np.r_[idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]]      # boundary loop
nt = len(top)
bot = top[ring].copy(); bot[:, 2] = 0.0
bi = nt + np.arange(len(ring))
ctr = nt + len(ring)
V = np.vstack([top, bot, [[top[:, 0].mean(), top[:, 1].mean(), 0.0]]])
r0, r1 = ring, np.roll(ring, -1); b0, b1 = bi, np.roll(bi, -1)
Fw = np.r_[np.stack([r0, b0, b1], 1), np.stack([r0, b1, r1], 1)]
Fb = np.stack([np.full(len(bi), ctr), b1, b0], 1)
F = np.r_[Ftop, Fw, Fb]


# walls and the bottom fan were built from the ring order; check them separately and flip if needed
for sl in (slice(len(Ftop), len(Ftop) + len(Fw)), slice(len(Ftop) + len(Fw), len(F))):
    P = V[F[sl]]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    if sl.start == len(Ftop) + len(Fw):
        bad = n[:, 2] > 0
    else:
        ctr_xy = V[:nt, :2].mean(0)
        bad = np.einsum("ij,ij->i", n[:, :2], P.mean(1)[:, :2] - ctr_xy) < 0
    Fs = F[sl]; Fs[bad] = Fs[bad][:, ::-1]; F[sl] = Fs
L = np.zeros(len(F), np.int64)
print(f"mesh {len(V):,} v {len(F):,} f  ({time.time() - T0:.1f}s)")


# ---------------------------------------------------------------- exact level-set split
def split(V, F, L, phi, eps=0.006):
    """Cut every face whose corners have phi < -eps AND phi > +eps along the linear zero of phi. Corners with
    |phi| <= eps count as ON the line (no re-cut of an edge cut before, no slivers). Shared cut points: conforming."""
    sg = np.where(phi < -eps, -1, np.where(phi > eps, 1, 0))
    S = sg[F]
    mixed = (S == -1).any(1) & (S == 1).any(1)
    if not mixed.any():
        return V, F, L
    Fm, Sm, Lm = F[mixed], S[mixed], L[mixed]
    has0 = (Sm == 0).any(1)
    nvx = len(V)
    # --- 3-way: lone vertex a (the sign that occurs once), b, c in winding order
    F3, S3, L3 = Fm[~has0], Sm[~has0], Lm[~has0]
    lone = np.where(((S3 == -1).sum(1) == 1)[:, None], S3 == -1, S3 == 1)
    k = lone.argmax(1)
    a, b, c = np.take_along_axis(F3, np.stack([k, (k + 1) % 3, (k + 2) % 3], 1), 1).T
    # --- 2-way: zero vertex z, then p, q in winding order (one -1, one +1)
    F2_, S2_, L2_ = Fm[has0], Sm[has0], Lm[has0]
    kz = (S2_ == 0).argmax(1)
    z, p, q = np.take_along_axis(F2_, np.stack([kz, (kz + 1) % 3, (kz + 2) % 3], 1), 1).T
    keys = np.r_[np.minimum(a, b) * nvx + np.maximum(a, b), np.minimum(a, c) * nvx + np.maximum(a, c),
                 np.minimum(p, q) * nvx + np.maximum(p, q)]
    uk, inv = np.unique(keys, return_inverse=True)
    lo, hi = uk // nvx, uk % nvx
    t = phi[lo] / (phi[lo] - phi[hi])
    P = V[lo] + t[:, None] * (V[hi] - V[lo])
    nid = nvx + np.arange(len(uk))
    n3 = len(a)
    ab, ac, pq = nid[inv[:n3]], nid[inv[n3:2 * n3]], nid[inv[2 * n3:]]
    V2 = np.vstack([V, P])
    d1 = np.linalg.norm(V2[ab] - V2[c], axis=1); d2 = np.linalg.norm(V2[b] - V2[ac], axis=1)
    sh = (d1 <= d2)[:, None]
    q1 = np.where(sh, np.stack([ab, b, c], 1), np.stack([ab, b, ac], 1))
    q2 = np.where(sh, np.stack([ab, c, ac], 1), np.stack([b, c, ac], 1))
    t1 = np.stack([a, ab, ac], 1)
    z1 = np.stack([z, p, pq], 1); z2 = np.stack([z, pq, q], 1)
    Fo = np.r_[F[~mixed], t1, q1, q2, z1, z2]
    Lo = np.r_[L[~mixed], L3, L3, L3, L2_, L2_]
    return V2, Fo, Lo


# ---------------------------------------------------------------- features
features = []          # for the layout json / G-code prediction


def band_curve(uv, w, label, fid, meta, margin=0.0):
    """uv: (N,2) centreline in the viewer frame, sampled finely; returns per-sample frame arrays"""
    p, n = normal_uv(uv[:, 0], uv[:, 1])
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    m = np.cross(n, t); m /= np.linalg.norm(m, axis=1, keepdims=True)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return dict(p=p, n=n, t=t, m=m, along=seg, L=seg[-1], hw=w / 2 + margin, label=label, fid=fid, meta=meta)


def resample_uv(fn, t0, t1, ds=0.01, n0=4000):
    tt = np.linspace(t0, t1, n0)
    uv = fn(tt)
    p = to_xyz(uv[:, 0], uv[:, 1])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    k = max(2, int(np.ceil(s[-1] / ds)) + 1)
    tt2 = np.interp(np.linspace(0, s[-1], k), s, tt)
    return fn(tt2)


def row_bands(name, phi_deg, kind):
    vk = CR * np.sin(np.radians(phi_deg))
    out = []
    for i, w in enumerate(WIDTHS):
        u0 = CU + H_START + H_PITCH * i
        for direction in ("H", "V"):
            if direction == "H":
                ext = MARGIN if kind == "white" else 0.0
                mk = lambda e: (lambda tt: np.stack([u0 - e + tt * (H_LEN + 2 * e), np.full_like(tt, vk)], 1))
                core = mk(0.0)
            else:
                uc = CU + V_START + V_PITCH * i
                ph0 = np.radians(phi_deg)
                mk = lambda e, uc=uc, ph0=ph0: (lambda tt: np.stack(
                    [np.full_like(tt, uc), CR * np.sin(ph0 + (-(V_HALF + e) + tt * 2 * (V_HALF + e)) / CR)], 1))
                core = mk(0.0)
            fid = f"{name}-{direction}{i + 1}"
            meta = dict(row=name, row_phi=phi_deg, direction=direction, width=w, kind=kind)
            if kind == "black":
                out.append(band_curve(resample_uv(core, 0, 1), w, 1, fid, meta))
            else:
                out.append(band_curve(resample_uv(mk(MARGIN), 0, 1), w, 1, fid + "-stripe", dict(meta, kind="stripe"),
                                      margin=MARGIN))
                out.append(band_curve(resample_uv(core, 0, 1), w, 2, fid, meta))
    return out


bands = []
for name, phi, kind in ROWS:
    bands += row_bands(name, phi, kind)

# discs: (centre uv, radius, label, fid, meta)
discs = []
for rname, dv in DOT_ROWS:
    for du, (kind, area) in zip(DOT_DU, DOT_KIND):
        r = np.sqrt(area / np.pi)
        cuv = (FU + du, FV + dv)
        fid = f"dot-{rname}-{kind[0].upper()}{area:g}"
        meta = dict(row=rname, kind=kind, area=area, r=r)
        if kind == "white":
            discs.append((cuv, WDISC_R, 1, fid + "-disc", dict(meta, kind="disc")))
            discs.append((cuv, r, 2, fid, meta))
        else:
            discs.append((cuv, r, 1, fid, meta))

# eyes
eyes = []
for eye in EYES:
    cu, cv = FU + eye["du"], FV + EYE_DV
    t = np.linspace(0, 2 * np.pi, 6000, endpoint=False)
    rim = np.stack([cu + EYE_AU * np.cos(t), cv + EYE_AV * np.sin(t)], 1)
    upper = resample_uv(lambda tt: np.stack([cu + EYE_AU * np.cos(tt), cv + EYE_AV * np.sin(tt)], 1), 0, np.pi)
    rim_p = to_xyz(rim[:, 0], rim[:, 1]); up_p = to_xyz(upper[:, 0], upper[:, 1])
    cr = IRIS_R * 0.42
    eyes.append(dict(eye=eye, cu=cu, cv=cv, rim=cKDTree(rim_p), up=cKDTree(up_p), up_p=up_p,
                     iris=to_xyz(cu, cv)[0], catch=to_xyz(cu - cr, cv + cr)[0], catch_r=np.sqrt(eye["catch"] / np.pi)))


def vertex_uv(V):
    return -V[:, 0], -V[:, 1]


def band_fields(V, group, maxd=3.0):
    """nearest band sample for every vertex -> s_perp, s_along, capsule g, plus the band index"""
    P = np.vstack([b["p"] for b in group])
    bid = np.concatenate([np.full(len(b["p"]), k) for k, b in enumerate(group)])
    M = np.vstack([b["m"] for b in group]); T = np.vstack([b["t"] for b in group])
    AL = np.concatenate([b["along"] for b in group])
    d, j = cKDTree(P).query(V, distance_upper_bound=maxd)
    far = ~np.isfinite(d)
    j = np.where(far, 0, j)
    dv = V - P[j]
    sp = np.einsum("ij,ij->i", dv, M[j]); sa = AL[j] + np.einsum("ij,ij->i", dv, T[j])
    hw = np.array([b["hw"] for b in group])[bid[j]]; Lb = np.array([b["L"] for b in group])[bid[j]]
    gcap = np.where(far, maxd, d) - (hw + 0.3)
    return sp, sa, gcap, hw, Lb, far, bid[j]


def paint_bands(V, F, L, group, label):
    for k in range(4):
        sp, sa, gcap, hw, Lb, far, _ = band_fields(V, group)
        f = [sp - hw, -sp - hw, sa - Lb, -sa][k]
        phi = np.where(far, 1.0, np.maximum(f, gcap))
        V, F, L = split(V, F, L, phi)
    C = V[F].mean(1)
    sp, sa, gcap, hw, Lb, far, _ = band_fields(C, group)
    inside = ~far & (np.abs(sp) < hw) & (sa > 0) & (sa < Lb)
    L[inside] = label
    return V, F, L


def paint_discs(V, F, L, group, label):
    P = np.vstack([to_xyz(*c) for c, *_ in group]); R = np.array([r for _, r, *_ in group])
    def fld(X):
        d, j = cKDTree(P).query(X)
        return d - R[j]
    V, F, L = split(V, F, L, fld(V))
    L[fld(V[F].mean(1)) < 0] = label
    return V, F, L


def eye_open_sd(X, e):
    d, _ = e["rim"].query(X)
    u, v = vertex_uv(X)
    ee = np.sqrt(((u - e["cu"]) / EYE_AU) ** 2 + ((v - e["cv"]) / EYE_AV) ** 2)
    return np.where(ee < 1, -d, d)


def sd_min(X, fns):
    return np.min(np.stack([f(X) for f in fns]), 0)


def paint_field(V, F, L, fns, label, pred=None):
    for f in fns:
        V, F, L = split(V, F, L, f(V))
    C = V[F].mean(1)
    ok = sd_min(C, fns) < 0 if pred is None else pred(C)
    L[ok] = label
    return V, F, L


# ---- pass 1: black (bands of black rows, stripes of white rows, black dots, discs round white dots, lashes, text)
blk = [b for b in bands if b["label"] == 1]
wht = [b for b in bands if b["label"] == 2]
V, F, L = paint_bands(V, F, L, blk, 1)
print(f"black bands done {len(F):,} f ({time.time() - T0:.1f}s)")
V, F, L = paint_discs(V, F, L, [d for d in discs if d[2] == 1], 1)


def lash_fns(e):
    w = e["eye"]["lash"]
    f_out = lambda X: e["up"].query(X)[0] - w                       # outer edge of the lash
    f_cut = lambda X: np.maximum(e["cv"] - vertex_uv(X)[1],          # v >= eye centre (upper lid only), kept local
                                 np.hypot(vertex_uv(X)[0] - e["cu"], vertex_uv(X)[1] - e["cv"]) - (EYE_AU + 1.2))
    f_rim = lambda X: eye_open_sd(X, e)                              # opening edge
    return f_out, f_cut, f_rim


for e in eyes:
    f_out, f_cut, f_rim = lash_fns(e)
    V, F, L = paint_field(V, F, L, [f_out, f_cut, f_rim], 1,
                          pred=lambda C, f_out=f_out, f_cut=f_cut, f_rim=f_rim: (f_out(C) < 0) & (f_cut(C) < 0) & (f_rim(C) > 0))
tf = lambda X: text_sdf(*vertex_uv(X)) + np.where(X[:, 2] > PLATE_T - 0.05, 0, 9.0)   # labels on the plate top only
V, F, L = paint_field(V, F, L, [tf], 1)
print(f"pass 1 black done {len(F):,} f ({time.time() - T0:.1f}s)")
# ---- pass 2: white (bands, white dots, sclera)
V, F, L = paint_bands(V, F, L, wht, 2)
V, F, L = paint_discs(V, F, L, [d for d in discs if d[2] == 2], 2)
for e in eyes:
    V, F, L = paint_field(V, F, L, [lambda X, e=e: eye_open_sd(X, e)], 2)
# ---- pass 3: black irises (clipped by the opening)
for e in eyes:
    fi = lambda X, e=e: np.linalg.norm(X - e["iris"], axis=1) - IRIS_R
    fo = lambda X, e=e: eye_open_sd(X, e)
    V, F, L = paint_field(V, F, L, [fi], 1, pred=lambda C, fi=fi, fo=fo: (fi(C) < 0) & (fo(C) < 0))
# ---- pass 4: white catchlights
for e in eyes:
    V, F, L = paint_field(V, F, L, [lambda X, e=e: np.linalg.norm(X - e["catch"], axis=1) - e["catch_r"]], 2)
print(f"paint done {len(V):,} v {len(F):,} f ({time.time() - T0:.1f}s)")

# ---------------------------------------------------------------- checks: watertight, orientation, areas
from collections import Counter  # noqa: E402
E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
_, cnt = np.unique(E[:, 0] * len(V) + E[:, 1], return_counts=True)
P = V[F]; cr_ = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(cr_, axis=1) / 2
vol = np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6
print(f"edges: {int((cnt != 2).sum())} not shared by exactly 2 faces; volume {vol:.1f} mm3; min face area {ar.min():.2e} mm2;"
      f" faces < 1e-6 mm2: {int((ar < 1e-6).sum())}")
assert (cnt == 2).all(), "mesh not watertight"
assert vol > 0, "mesh inside out"
for lab in (1, 2):
    print(f"label {lab}: {ar[L == lab].sum():.1f} mm2")
np.savez_compressed(OUT / "coupon.npz", v=V.astype(np.float64), f=F.astype(np.int64), l=L.astype(np.uint8))

# ---------------------------------------------------------------- layout json (model mm, before export placement)
lay = []
for b in bands:
    sl = print_slope(b["n"])
    lay.append(dict(id=b["fid"], label=int(b["label"]), **b["meta"], length=round(float(b["L"]), 3),
                    slope_print_deg=[round(float(sl.min()), 1), round(float(np.median(sl)), 1), round(float(sl.max()), 1)],
                    centre=b["p"][::5].round(4).tolist(), normal=b["n"][::5].round(4).tolist(),
                    tangent=b["t"][::5].round(4).tolist()))
for cuv, r, lab, fid, meta in discs:
    p, n = normal_uv(np.array([cuv[0]]), np.array([cuv[1]]))
    lay.append(dict(id=fid, label=int(lab), **meta, radius=round(float(r), 4), centre=p.round(4).tolist(),
                    normal=n.round(4).tolist(), slope_print_deg=[round(float(print_slope(n)[0]), 1)] * 3))
for e in eyes:
    p, n = normal_uv(np.array([e["cu"]]), np.array([e["cv"]]))
    # lash centreline = the upper rim pushed out by w/2 along the surface (approx: rim samples, judged with w/2 tol)
    up = e["up_p"]
    lay.append(dict(id=f"eye-{e['eye']['side']}-lash", label=1, kind="lash", width=e["eye"]["lash"], direction="arc",
                    row="face", rim=up[::5].round(4).tolist(), centre=up[::5].round(4).tolist(),
                    slope_print_deg=[round(float(print_slope(n)[0]), 1)] * 3,
                    catch_area=e["eye"]["catch"], catch_centre=np.asarray(e["catch"]).round(4).tolist(),
                    catch_r=round(float(e["catch_r"]), 4)))
(OUT / "coupon_layout.json").write_text(json.dumps(dict(rows=ROWS, widths=WIDTHS, tilt_x=-45.0, features=lay)))
print(f"wrote {OUT / 'coupon.npz'} and coupon_layout.json ({time.time() - T0:.1f}s)")
