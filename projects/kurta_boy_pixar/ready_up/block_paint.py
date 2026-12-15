"""kurta boy upright READY: paint support BLOCKERS (Orca paint_supports="8") on the face, the front hair and the hands,
so no support touches skin or the face (owner 2026-12-15: "print boy upfront with easy to remove support which won't
leave marks").  Supports stay allowed under the chin/jaw (skin facing down below z 93: hidden by the collar), on the
back of the hair, under the kurta hem and inside the arms.  Faces are matched by order (export keeps the npz order;
checked by centroid).   usage: block_paint.py IN.3mf model.npz OUT.3mf"""
import re, sys, zipfile
import numpy as np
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
x, y, zz = C.T
skin = L == 0
jaw_ok = skin & (zz < 93) & (N[:, 2] < -0.3)              # under the chin / jaw / neck underside: hidden by the collar
face = (zz > 92) & (y < -6) & (np.abs(x) < 24)              # the whole face front: skin, eyes, brows, fringe
front_hair = (L == 1) & (zz > 115) & (y < -8)
block = (skin & ~jaw_ok) | face | front_hair
print(f'blockers: {int(block.sum()):,} faces, {A[block].sum():.0f} mm2 (skin {A[block & skin].sum():.0f}, face box '
      f'{A[block & face].sum():.0f}, front hair {A[block & front_hair].sum():.0f}); steep-down (n_z < -0.7) blocked '
      f'{A[block & (N[:, 2] < -0.7)].sum():.1f} mm2; chin/jaw left open {A[jaw_ok].sum():.0f} mm2')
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
np.save(dst + '.block.npy', block)
print('wrote', dst)
