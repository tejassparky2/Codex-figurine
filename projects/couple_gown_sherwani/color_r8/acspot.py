"""Autocheck at one spot, with the gate's own cameras (autocheck.tiles) and analyse(): the findings near a point,
the faces behind each one (pixel mask -> face ids), measured on the mesh; optionally FIX them (the face-level
change autocheck would make, apply_change, restricted to faces within R mm of the point), then smooth the new edge on
the mesh (smooth3d, conforming) so it is not face-stepped.

usage: acspot.py part.npz X,Y,Z ANGLE[,ANGLE..] [--r 2.0] [--kinds strand,island] [--fix out.npz] [--img out.jpg]
ANGLE = autocheck view angle (a+0 -> 0, a-40 -> -40; camera at -(sin a, cos a, 0)).

Measures per finding: mesh area of its faces, median |cos| to the view (autocheck skips strands below 0.35 as
edge-on), and the on-mesh half-width = the largest distance from one of its faces to a face of another colour."""
import sys, time, json
from pathlib import Path
import numpy as np
import cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

ROOT = Path(r"C:\Users\tejas\Documents\figurines")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import autocheck as AC
from pipeline import model as M

HEX = ["#E6BAA8", "#0E0E10", "#FFFFFF", "#FFCC33", "#854C83"]


def scene(zf):
    z = np.load(zf)
    V = np.asarray(z["v"], np.float32); F = np.asarray(z["f"], np.int32)
    L = np.asarray(z["l"]).astype(np.int16).copy()
    sc = AC.Scene(V, F, L, M.read_palette(",".join(HEX)), np.asarray(z["protect"], bool))
    return z, sc


def spot(sc, p, angles, r, kinds, fix=False):
    """-> list of findings near p (with 'faces'), number of faces changed"""
    out, nchg = [], 0
    p = np.asarray(p, np.float32)
    for ang in angles:
        for cam in AC.tiles(sc.V, ang):
            q = cam.project(p[None])[0]
            mpx = cam.view["margin_px"]
            if not (mpx <= q[0] < cam.W - mpx and mpx <= q[1] < cam.H - mpx):
                continue
            found, ch, ids = AC.analyse(sc, cam, kinds)
            if ch is None:
                continue
            idc = np.where(ids >= 0, ids, 0)
            near_px = (ids >= 0) & (np.linalg.norm(sc.cen[idc] - p, axis=-1) < r)
            lab, n = ndi.label(ch >= 0, structure=np.ones((3, 3)))
            for f in found:
                if np.linalg.norm(np.asarray(f["at"]) - p) > r:
                    continue
                x, y = f["px"]
                # this finding's pixels: changed pixels of the components that hold its faces near its centre
                comp = np.unique(lab[max(y - 40, 0):y + 40, max(x - 40, 0):x + 40])
                comp = comp[comp > 0]
                fm = np.isin(lab, comp) & near_px
                fids = np.unique(ids[fm & (ids >= 0)])
                f["faces"] = fids
                f["cam"] = cam
                out.append(f)
            if fix:
                ch2 = np.where(near_px, ch, -1).astype(np.int16)
                nchg += AC.apply_change(sc, cam, ch2, ids)
                sc.relabel()
    return out, nchg


def measure(sc, f):
    fid = f["faces"]
    if not len(fid):
        return {}
    T = sc.V[sc.F[fid]].astype(np.float64)
    A = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    cam = f["cam"]
    cosv = np.abs(sc.nrm[fid] @ np.asarray(cam.f, np.float32))
    lab = f["from"]
    c = sc.cen[fid]
    box = np.flatnonzero(np.linalg.norm(sc.cen - c.mean(0), axis=1) < 4.0)
    other = box[sc.L[box] != lab]
    hw = cKDTree(sc.cen[other]).query(c[sc.L[fid] == lab])[0] if len(other) and (sc.L[fid] == lab).any() else np.zeros(1)
    return dict(mesh_mm2=round(float(A.sum()), 3), median_cos=round(float(np.median(cosv)), 2),
                half_width_mm=round(float(hw.max()), 3), faces=int(len(fid)))


if __name__ == "__main__":
    a = sys.argv
    zf = a[1]; p = [float(x) for x in a[2].split(",")]; angles = [float(x) for x in a[3].split(",")]
    r = float(a[a.index("--r") + 1]) if "--r" in a else 2.0
    kinds = tuple(a[a.index("--kinds") + 1].split(",")) if "--kinds" in a else ("strand", "island")
    fixp = a[a.index("--fix") + 1] if "--fix" in a else None
    t0 = time.time()
    z, sc = scene(zf); L0 = sc.L.copy()
    print(f"scene {time.time() - t0:.1f} s")
    rounds = 3 if fixp else 1
    for rd in range(rounds):
        found, nchg = spot(sc, p, angles, r, kinds, fix=bool(fixp))
        for f in found:
            print(f"  round {rd} {f['view']:10s} {f['kind']:6s} {f['area_mm2']:.3f} mm2 (view)  {f['from']}->{f['to']}  "
                  f"at {f['at']}  {measure(sc, f)}  {f['note']}")
        print(f"round {rd}: {len(found)} findings near the spot, {nchg} faces changed  ({time.time() - t0:.1f} s)")
        if not fixp or nchg == 0:
            break
    if fixp:
        out = {k: z[k] for k in z.files}; out["l"] = sc.L.astype(z["l"].dtype)
        np.savez(fixp, **out)
        print(f"wrote {fixp}: {int((sc.L != L0).sum())} faces changed in total")
