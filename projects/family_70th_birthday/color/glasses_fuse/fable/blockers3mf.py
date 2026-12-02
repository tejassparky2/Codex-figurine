"""Paint Orca support BLOCKERS (paint_supports="8") on the frame-colour faces under the upper rims (lens tops) of a
part's print 3MF.  usage: blockers3mf.py <name> <frame_label> <part.npz> <src.3mf> <dst.3mf> [prefuse.npz]
Zone: frame colour, inside each lens opening's column span (+0.5 mm), from 0.6 mm below the lens-top edge to 4 mm above
it (frame up axis), anywhere from the rim front back to the face."""
import json, sys, zipfile, re
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, ".")
import frame_measure as fm
C = "C:/Users/tejas/Documents/figurines/projects/family_70th_birthday/color/"


def zone_faces(name, FL, part, ref=None, below=0.6, above=4.0, side=0.5, quiet=False):
    z = np.load(C + f"glasses_fuse/fill_{name}.npz"); d = -z["fwd"]; p0 = z["p0"]
    ref = ref or C + f"parts_prefuse/{name}.npz"
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        g = fm.measure(name, ref, part, FL, p0, d, 30, 16)
    M = g["Mt"] | g["M"]
    lens = ndimage.binary_fill_holes(M) & ~M
    ll, nl = ndimage.label(lens); ls = ndimage.sum(lens, ll, range(1, nl + 1)) * fm.PX ** 2
    P = np.load(part); V, F, L = P["v"].astype(float), P["f"].astype(np.int64), P["l"].astype(int)
    c = V[F].mean(1) - (p0 - g["d"] * 60)
    x, y, t = c @ g["r"], c @ g["up"], c @ g["d"]
    HW, HH = 30, 16
    col = np.clip(((x + HW) / fm.PX).astype(int), 0, M.shape[1] - 1)
    sel = np.zeros(len(F), bool)
    k = int(side / fm.PX)
    for i in np.flatnonzero(ls > 20) + 1:
        Lm = ll == i
        has = Lm.any(0)
        top = np.where(has, HH - (np.argmax(Lm, 0) + 0.0) * fm.PX, np.nan)       # y of the lens-top edge per column
        hs = ndimage.binary_dilation(has, iterations=k)
        idx = ndimage.distance_transform_edt(~has, return_distances=False, return_indices=True)[0]
        top = top[idx]
        inx = hs[col] & (np.abs(x) < HW)
        sel |= inx & (L == FL) & (y > top[col] - below) & (y < top[col] + above)
    tf = np.median(t[sel]) if sel.any() else 60
    sel &= (t > 60 - 6) & (t < 60 + 12)
    if not quiet:
        print(f"{name}: {sel.sum()} frame faces in the lens-top zone")
    return sel, (V, F, L)


def write(src, dst, name, sel, V, F, attr=b'paint_supports="8" '):
    off = np.array(json.load(open(str(src) + ".placement.json"))["offset"]) if not isinstance(src, tuple) else src[1]
    zi = zipfile.ZipFile(src)
    obj = [n for n in zi.namelist() if n.startswith("3D/Objects/")][0]
    body = zi.read(obj)
    i0 = body.index(b"<vertices>"); i1 = body.index(b"</vertices>")
    vs = np.array(re.findall(rb'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body[i0:i1]), float)
    parts = body[i1:].split(b"<triangle ")
    tri = np.array([re.match(rb'v1="(\d+)" v2="(\d+)" v3="(\d+)"', p).groups() for p in parts[1:]], np.int64)
    cen3 = vs[tri].mean(1) - off
    dist, nn = cKDTree(V[F].mean(1)).query(cen3)
    print(f"  3MF triangles {len(tri)}, part faces {len(F)}, centroid match max {dist.max():.4f} mm")
    pick = sel[nn]
    for i in np.flatnonzero(pick):
        parts[i + 1] = attr + parts[i + 1]
    out = body[:i1] + b"<triangle ".join(parts)
    zo = zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=1)
    for n in zi.namelist():
        zo.writestr(n, out if n == obj else zi.read(n))
    zo.close()
    import shutil
    shutil.copy(str(src) + ".placement.json", str(dst) + ".placement.json")
    print(f"  wrote {dst}: {int(pick.sum())} triangles painted as support blockers")
    return pick


if __name__ == "__main__":
    name, FL, part, src, dst = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
    sel, (V, F, L) = zone_faces(name, FL, part)
    np.save(dst + ".blockfaces.npy", sel)
    write(src, dst, name, sel, V, F)
