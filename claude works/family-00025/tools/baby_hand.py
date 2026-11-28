"""Five-digit baby hand (owner 2026-11-28: "both palms had 4 fingers not 5"; customer wants the other palm too).
A chubby open baby hand is built as a signed-distance field: palm slab + thenar pad + wrist, four 3-segment fingers and
a 2-segment thumb as capsules, all blended with a smooth minimum (no seams). It is polygonised with marching cubes in a
local frame (x = toward the fingers, y = thumb side, z = palm normal) and placed at a wrist.
Library: hand_mesh(W, f, n, side, scale, curl, spread, vox) -> (V, F) watertight; side 'R' or 'L'."""
import numpy as np
from skimage.measure import marching_cubes

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def capsule(P, A, B, r):
    pa, ba = P - A, B - A; h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r
def ellipsoid(P, c, rad):
    q = (P - c) / rad; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / rad, axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def rbox(P, c, half, r):
    q = np.abs(P - c) - (np.asarray(half) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r

def rot(v, axis, deg):
    axis = axis / np.linalg.norm(axis); a = np.radians(deg)
    return v * np.cos(a) + np.cross(axis, v) * np.sin(a) + axis * (axis @ v) * (1 - np.cos(a))

def roundcone(P, A, B, r1, r2):
    """capsule with radius r1 at A and r2 at B (exact enough for small taper)"""
    pa, ba = P - A, B - A; L2 = ba @ ba; h = np.clip((pa @ ba) / L2, 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - (r1 + (r2 - r1) * h)

def finger(P, base, d, lens, rads, curl, k):
    """tapered segments from base along d, bending toward +z (palm side) by curl deg per joint; joints blend softly"""
    dist = None; p = np.array(base, float); dd = np.array(d, float) / np.linalg.norm(d)
    side = np.cross(dd, [0, 0, 1.0]); side = side / (np.linalg.norm(side) + 1e-9)
    rr = list(rads) + [rads[-1] * 0.9]
    for i, L in enumerate(lens):
        q = p + dd * L; seg = roundcone(P, p, q, rr[i], rr[i + 1])
        dist = seg if dist is None else smin(dist, seg, 0.12)
        p = q; dd = rot(dd, side, -curl)
    return dist

def hand_sdf(P, scale=1.0, curl=12.0, spread=1.0, k=0.9, wdir=(-1.0, 0.0, 0.0), wlen=5.5, wrad=3.2, wellip=None):
    P = P / scale
    d = ellipsoid(P, np.array([3.9, 0.0, -0.2]), np.array([4.6, 4.7, 2.0]))             # palm (rounded, chubby)
    d = smin(d, rbox(P, np.array([4.2, 0.0, -0.35]), (3.4, 3.7, 1.55), 1.45), 1.2)     # flatten the palm a little
    d = smin(d, ellipsoid(P, np.array([2.5, 2.4, 0.5]), np.array([2.7, 1.9, 1.45])), k)  # thenar pad
    d = smin(d, ellipsoid(P, np.array([2.4, -2.5, 0.35]), np.array([2.7, 1.6, 1.25])), k)  # hypothenar pad
    wd = np.asarray(wdir, float); wd = wd / np.linalg.norm(wd)
    if wellip is None:
        d = smin(d, capsule(P, np.array([0.6, 0, -0.3]) + wd * wlen, np.array([0.6, 0, -0.3]), wrad), 1.4)  # wrist, along the forearm
    else:                                   # elliptical wrist matching the forearm section: (axis_a local, ra, rb)
        ea, ra, rb = wellip[:3]; ra2, rb2 = (wellip[3], wellip[4]) if len(wellip) > 3 else (ra, rb)   # taper: wrist -> far end
        ea = np.asarray(ea, float); ea = ea - (ea @ wd) * wd; ea /= np.linalg.norm(ea); eb = np.cross(wd, ea)
        A0 = np.zeros(3); pa = P - A0; h = np.clip(pa @ wd, 0, wlen); o = pa - h[..., None] * wd
        u = h / wlen; RA = ra + (ra2 - ra) * u; RB = rb + (rb2 - rb) * u; mr = np.minimum(RA, RB)
        q = np.stack([o @ ea / RA, o @ eb / RB, (o @ wd) / mr], -1); dw = (np.linalg.norm(q, axis=-1) - 1) * mr
        d = smin(d, dw, 1.4)
    FING = [(3.6, 7.0, (1.75, 1.45, 1.2), (1.2, 1.13, 1.05)),          # index  (y, spread deg, segs, radii)
            (1.2, 1.5, (1.95, 1.65, 1.35), (1.24, 1.17, 1.08)),        # middle
            (-1.2, -4.5, (1.85, 1.55, 1.25), (1.18, 1.11, 1.03)),      # ring
            (-3.55, -11.0, (1.5, 1.25, 1.0), (1.05, 0.99, 0.92))]      # little
    df = None
    for y, sp, lens, rads in FING:                                     # fingers: hard union with each other (grooves stay)
        base = np.array([7.2, y, -0.2]); dd = rot(np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), sp * spread)
        g = finger(P, base, dd, lens, rads, curl, k); df = g if df is None else np.minimum(df, g)
    d = smin(d, df, 0.55)
    tb = np.array([2.8, 3.2, -0.15]); td = np.array([0.80, 0.55, 0.22])                  # thumb
    d = smin(d, finger(P, tb, td, (2.3, 1.9, 1.5), (1.38, 1.3, 1.18), curl * 0.7, k), 0.8)
    return d * scale

def hand_mesh(W, f, n, side='R', scale=1.0, curl=12.0, spread=1.0, vox=0.06, extra=None, arm=None, wlen=5.5, wrad=3.2, wellip=None):
    f = np.asarray(f, float); f /= np.linalg.norm(f); n = np.asarray(n, float); n = n - (n @ f) * f; n /= np.linalg.norm(n)
    s = np.cross(f, n) if side == 'R' else np.cross(n, f)                  # thumb side
    R = np.stack([f, s, n], 0)
    wdir = (R @ (-np.asarray(arm, float))) if arm is not None else np.array([-1.0, 0, 0])
    wend = np.array([0.6, 0, -0.3]) + wdir / np.linalg.norm(wdir) * wlen; wr = wrad if wellip is None else max(wellip[1:])
    lo = np.minimum(np.array([-3.0, -8.0, -5.5]) * scale, wend - wr - 1.5); hi = np.maximum(np.array([17.0, 11.5, 7.0]) * scale, wend + wr + 1.5)
    nx, ny, nz = [int(np.ceil((hi[i] - lo[i]) / vox)) + 1 for i in range(3)]
    xs, ys, zs = [lo[i] + np.arange(m_) * vox for i, m_ in enumerate((nx, ny, nz))]
    G = np.stack(np.meshgrid(xs, ys, zs, indexing='ij'), -1).reshape(-1, 3)
    D = np.empty(len(G), 'f4')
    for i in range(0, len(G), 2_000_000): D[i:i + 2_000_000] = hand_sdf(G[i:i + 2_000_000], scale, curl, spread, wdir=wdir, wlen=wlen, wrad=wrad, wellip=None if wellip is None else (R @ np.asarray(wellip[0], float),) + tuple(wellip[1:]))
    if extra is not None: D = np.minimum(D, extra(G).astype('f4'))
    D = D.reshape(nx, ny, nz)
    v, fc, _, _ = marching_cubes(D, 0.0, spacing=(vox, vox, vox))
    v = v + lo
    Vw = W + v @ R
    fc = fc.astype(np.int64)
    P0 = Vw[fc]; vol = np.einsum('ij,ij->i', P0[:, 0], np.cross(P0[:, 1], P0[:, 2])).sum() / 6
    return Vw, (fc if vol > 0 else fc[:, ::-1])
