"""krishna READY (straight): paint support BLOCKERS (Orca paint_supports="8") on the face (all labels: skin, eyes, brows,
moustache, beard, tilak), the front hair, both hands, the feet and the flute (coordinator brief 2026-12-15 after the
owner's "krishna ok"; precedent projects/kurta_boy_pixar/ready_up/block_paint.py).  Regions in the colour frame
(= the READY mesh: export keeps the npz face order, checked by centroid):
  face       head frame (color_r1c r.abh): |a| < 19, -34 < b < 13, h > -12 (the whole face front incl. beard + chin),
             EXCEPT the steep underside of the chin beard (n_z < -0.6, b < -18): supports allowed there (kurta chin rule)
  front hair black, head frame h > -6, -32 < b < 30, |a| < 32 (locks in front of the ears included)
  hands      skin in the cheek-fist box x -38..-11, z 57..83 and the flute-hand box x -13..11, z 33..53, y < 0
  feet       skin below z 20
  flute      gold faces within 3.4 mm of the flute axis (the bar is ~6 mm wide) (RANSAC line on the gold, length >= 35 mm, running up to the
             viewer-right as in the art; a first try without the direction found a necklace/armlet line)
  hem pocket (READY-2) downward faces (n_z < -0.2, centroid z < 3) of the pocket under the hem curl at the plate,
             front-left (x -48.5..-41.5, y -21.5..-14.5): fragile #4 had 232 support touches TRAPPED there; the
             fill was not used because it shows through the open slit (READY2_strength.jpg render check)
usage: block_paint.py IN.3mf model.npz OUT.3mf"""
import re, sys, zipfile, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r
src, npz, dst = sys.argv[1:4]
z = np.load(npz); V, F, L = z['v'].astype(float), z['f'], z['l']
zi = zipfile.ZipFile(src); NAME = [n for n in zi.namelist() if n.startswith('3D/Objects/') and n.endswith('.model')][0]; xml = zi.read(NAME)
VV = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', xml), float)
tri_re = re.compile(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"([^/]*)/>')
FF = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', xml), np.int64)
assert len(FF) == len(F), (len(FF), len(F))
W = VV - (VV.min(0) - V.min(0))
err = np.abs(W[FF].mean(1) - V[F].mean(1)).max(); print(f'face order check: max centroid error {err:.4f} mm'); assert err < 0.01
C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = np.linalg.norm(N, axis=1) / 2
N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
x, y, zz = C.T; a, b, h = r.abh(C)
skin, black, gold = L == 0, L == 1, L == 3
face = (np.abs(a) < 19) & (b > -34) & (b < 13) & (h > -12)
chin_under = face & (N[:, 2] < -0.6) & (b < -18)          # steep underside of the chin beard: supports allowed (kurta chin rule)
face &= ~chin_under
front_hair = black & (h > -6) & (b > -32) & (b < 30) & (np.abs(a) < 32)
hands = skin & (((x > -38) & (x < -11) & (zz > 57) & (zz < 83)) | ((x > -13) & (x < 11) & (zz > 33) & (zz < 53) & (y < 0)))
feet = skin & (zz < 20)
# flute: RANSAC lines through the gold (Tripo's flute is not one straight cylinder: the part above the hand is fitted
# separately in the upper-right box), each running up to the viewer-RIGHT as in the art
rng = np.random.default_rng(0)
def ransac(gi, minlen):
    P = C[gi]; best = (0, None)
    for _ in range(4000):
        i, j = rng.choice(len(P), 2, replace=False); d = P[j] - P[i]; ln = np.linalg.norm(d)
        if ln < minlen: continue
        u = d / ln
        if u[2] < 0: u = -u
        if u[0] < 0.35 or u[2] < 0.35: continue
        q = P - P[i]; t = q @ u; dist = np.linalg.norm(q - t[:, None] * u, axis=1)
        inl = (dist < 2.2)
        if inl.sum() > best[0]: best = (int(inl.sum()), (P[i].copy(), u, float(t[inl].min()), float(t[inl].max())))
    p0, u, t0, t1 = best[1]; q = C - p0; t = q @ u; dist = np.linalg.norm(q - t[:, None] * u, axis=1)
    m = gold & (dist < 3.4) & (t > t0 - 1) & (t < t1 + 1)
    return m, {"from": (p0 + u * t0).round(1).tolist(), "to": (p0 + u * t1).round(1).tolist(), "length_mm": round(t1 - t0, 1), "inliers": best[0]}
f1, ax1 = ransac(np.flatnonzero(gold & (zz > 25) & (zz < 60) & (x > -25) & (x < 12)), 25)
f2, ax2 = ransac(np.flatnonzero(gold & ~f1 & (zz > 50) & (zz < 85) & (x > 3) & (x < 35)), 18)
flute = f1 | f2
hem_pocket = (N[:, 2] < -0.2) & (zz < 3.0) & (x > -48.5) & (x < -41.5) & (y > -21.5) & (y < -14.5)
block = face | front_hair | hands | feet | flute | hem_pocket
rep = {k: round(float(A[m].sum()), 1) for k, m in (("face", face), ("front_hair", front_hair & ~face), ("hands", hands), ("feet", feet), ("flute", flute), ("hem_pocket", hem_pocket), ("all", block))}
rep["flute_axis"] = [ax1, ax2]
rep["chin_underside_open_mm2"] = round(float(A[chin_under].sum()), 1)
rep["steep_down_blocked_mm2"] = round(float(A[block & (N[:, 2] < -0.7)].sum()), 1)
print(json.dumps(rep))
it = iter(block)
def sub(m):
    rest = m.group(4)
    if next(it):
        rest = re.sub(rb'\s*paint_supports="[^"]*"', b"", rest) + b' paint_supports="8"'
    return b'<triangle v1="' + m.group(1) + b'" v2="' + m.group(2) + b'" v3="' + m.group(3) + b'"' + rest + b"/>"
new = tri_re.sub(sub, xml)
with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zo:
    for info in zi.infolist():
        zo.writestr(info, new if info.filename == NAME else zi.read(info.filename))
np.save(dst + '.block.npy', block); json.dump(rep, open(dst + '.block.json', 'w'), indent=1)
print('wrote', dst)
