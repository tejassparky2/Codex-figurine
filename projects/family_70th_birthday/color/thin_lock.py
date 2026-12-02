"""Family 70th: specs locked by geometry, the repo method (Codex-figurine wedding-u1-skill/coloring/thin_network_lock.py,
PLAYBOOK 4.1; man-with-drink "Glasses done" round 3).  Applied as the LAST step so nothing paints over it.
Cone thickness: 9 inward rays (axis + 8 at 40 deg), shortest exit (embree here: same rays, much faster on 11 M faces).
A wire exits within ~1.5x its diameter in some direction; skin over a skull does not.  Thin faces inside each glasses
box, connected networks of >= MIN_FACES, become the frame colour.
usage: python thin_lock.py in.npz out.npz      (v, f, l, parent)
"""
import sys
from pathlib import Path

import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402

BLACK, LBLUE = 1, 3
TMAX = 1.25
MIN_FACES = 300
# person: x0, x1, y0, y1, z0, z1, frame colour (boxes reach back to the ears for the arms)
BOX = {0: (-88.0, -40.0, -30.0, 6.0, 110.0, 124.0, BLACK),
       1: (-44.0, -3.0, -26.0, 8.0, 100.0, 114.0, BLACK),
       5: (29.0, 58.0, -30.0, 2.0, 72.0, 82.0, LBLUE)}


def cone_thickness(scene, c, n):
    a_ = np.where(np.abs(n[:, :1]) < .9, [[1., 0, 0]], [[0, 1., 0]])
    t1 = np.cross(n, a_); t1 /= np.linalg.norm(t1, axis=1, keepdims=True); t2 = np.cross(n, t1)
    org = (c - n * 2e-3).astype(np.float32)
    best = np.full(len(c), 99.0)
    dirs = [-n] + [-(np.cos(np.deg2rad(40)) * n + np.sin(np.deg2rad(40)) * (np.cos(k) * t1 + np.sin(k) * t2))
                   for k in np.linspace(0, 2 * np.pi, 8, endpoint=False)]
    for d in dirs:
        d = d / np.linalg.norm(d, axis=1, keepdims=True)
        r = scene.run(org, d.astype(np.float32), output=1)
        hit = r["primID"] >= 0
        best[hit] = np.minimum(best[hit], r["tfar"][hit])
    return best


def lock(V, F, L, person_f):
    """frame faces = thin (cone < TMAX) AND on the drawn frame in the front design (dilated 0.4 mm) AND within the
    frame's depth (<= 1.5 mm behind the frame front there) AND coloured frame or skin (never hair).
    The repo's 'networks of >= 300 faces' alone is not enough at this scale: nostrils, ear rims, hair tips and brows
    on 35 mm heads are also < 1.25 mm thick."""
    import face_design as FD
    from scipy import ndimage as ndi
    D = np.load(H / "views" / "face_cls.npy"); J = np.load(H / "views" / "face_ids.npy")
    zp = np.load(H / "printable.npz"); cpz = zp["v"][zp["f"].astype(np.int64)].mean(1)
    front_y = np.where(J >= 0, cpz[np.maximum(J, 0), 1], np.nan)
    nrm, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    L = L.copy()
    col = np.floor((c[:, 0] - FD.FX0) * FD.PPM).astype(int); row = np.floor((FD.FZ1 - c[:, 2]) * FD.PPM).astype(int)
    inm = (col >= 0) & (col < D.shape[1]) & (row >= 0) & (row < D.shape[0])
    for p, (x0, x1, y0, y1, z0, z1, fc) in BOX.items():
        fmask = ndi.binary_dilation(D == fc, iterations=int(0.4 * FD.PPM))
        fmask5 = ndi.binary_dilation(D == fc, iterations=int(0.5 * FD.PPM))
        reg = np.flatnonzero((person_f == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1)
                             & (c[:, 2] > z0) & (c[:, 2] < z1) & inm & np.isin(L, [fc, 0]))
        import eyes_pixar as EP
        ineye = np.zeros(len(reg), bool)
        for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
            ineye |= (np.abs(c[reg, 0] - ex) < hx) & (np.abs(c[reg, 2] - ez) < hz)
        reg = reg[~ineye]                                    # never inside an eye opening (lower lids)
        # the nose between the lenses (below their centre) is never frame unless the drawn frame is there
        r0b, r1b = int((FD.FZ1 - z1) * FD.PPM), int((FD.FZ1 - z0) * FD.PPM)
        c0b, c1b = int((x0 - FD.FX0) * FD.PPM), int((x1 - FD.FX0) * FD.PPM)
        Dfc = D[r0b:r1b, c0b:c1b] == fc
        hol = ndi.binary_fill_holes(Dfc) & ~Dfc
        lbh, nh = ndi.label(hol)
        nosepx = np.zeros(D.shape, bool)
        if nh >= 2:
            hs = ndi.sum(hol, lbh, range(1, nh + 1)); two = 1 + np.argsort(hs)[-2:]
            ext = sorted((np.flatnonzero((lbh == k).any(0)).min(), np.flatnonzero((lbh == k).any(0)).max(),
                          np.flatnonzero((lbh == k).any(1)).mean()) for k in two)
            sub = np.zeros(Dfc.shape, bool)
            sub[int((ext[0][2] + ext[1][2]) / 2):, ext[0][1] + 1:ext[1][0]] = True
            nosepx[r0b:r1b, c0b:c1b] = sub & ~Dfc
        nosef = np.zeros(len(F), bool); nosef[inm] = nosepx[row[inm], col[inm]]
        reg = reg[~nosef[reg]]
        inD = D[row[reg], col[reg]] == fc
        f15 = ndi.binary_dilation(D == fc, iterations=int(0.15 * FD.PPM))
        reg = reg[inD | ((nrm[reg, 1] > -0.6) & f15[row[reg], col[reg]])]   # outside the frame: rim walls only, at its edge
        on = fmask[row[reg], col[reg]]
        fy = front_y[row[reg], col[reg]]
        wall = nrm[reg, 1] > -0.6
        reg = reg[on & (c[reg, 1] < np.nan_to_num(fy, nan=-1e9) + np.where(wall, 3.0, 1.5))]   # rim walls reach back
        near = (person_f == p) & (c[:, 0] > x0 - 5) & (c[:, 0] < x1 + 5) & (c[:, 2] > z0 - 5) & (c[:, 2] < z1 + 5)
        scene = rtcs.EmbreeScene(); TriangleMesh(scene, V[F[near]].astype(np.float32))
        best = cone_thickness(scene, c[reg], nrm[reg])
        mask = reg[best < np.where(nrm[reg, 1] > -0.6, 1.8, 1.5)]   # rim walls (1.2-1.5 mm rims); eyes, lids excluded
        print(f"specs person {p}: on-frame candidates {len(reg)} | thin -> frame {len(mask)} faces "
              f"({area[mask].sum():.1f} mm2) | repainted {int((L[mask] != fc).sum())} ({area[mask][L[mask] != fc].sum():.1f} mm2)",
              flush=True)
        L[mask] = fc
        # chunky frame parts (hinge blocks, corners) inside the drawn frame, near its front: thin compared with a head
        inF = np.zeros(len(F), bool); inF[inm] = D[row[inm], col[inm]] == fc
        boxm = (person_f == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0)             & (c[:, 2] < z1) & inm
        fyall = np.full(len(F), np.nan); fyall[inm] = front_y[row[inm], col[inm]]
        eyem = np.zeros(len(F), bool)
        for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
            eyem |= (np.abs(c[:, 0] - ex) < hx) & (np.abs(c[:, 2] - ez) < hz)
        nearF = np.zeros(len(F), bool); nearF[inm] = fmask5[row[inm], col[inm]]
        eyem5 = np.zeros(len(F), bool)
        for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
            eyem5 |= (np.abs(c[:, 0] - ex) < hx + 0.5) & (np.abs(c[:, 2] - ez) < hz + 0.5)
        reg2 = np.flatnonzero(boxm & inF & (c[:, 1] < np.nan_to_num(fyall, nan=-1e9) + 2.0) & ~eyem & (L != fc)
                              & ~nosef)
        b2 = cone_thickness(scene, c[reg2], nrm[reg2]) if len(reg2) else np.zeros(0)
        m2 = reg2[b2 < 3.0]
        L[m2] = fc
        if fc == BLACK:          # black frames: hinge blocks beside the drawn frame (their tops and sides, not the face)
            reg4 = np.flatnonzero(boxm & nearF & ~eyem5 & ~nosef & (nrm[:, 1] > -0.5) & (L != fc)
                                  & (c[:, 1] < np.nan_to_num(fyall, nan=-1e9) + 2.5))
            b4 = cone_thickness(scene, c[reg4], nrm[reg4]) if len(reg4) else np.zeros(0)
            m4 = reg4[b4 < 2.5]
            L[m4] = fc
            m2 = np.r_[m2, m4]
        # frame colour on the head BEHIND the frame (texture shadow; seen at an angle) -> skin
        reg3 = np.flatnonzero(boxm & (L == fc) & (c[:, 1] > np.nan_to_num(fyall, nan=1e9) + 0.3) & ~eyem)
        b3 = cone_thickness(scene, c[reg3], nrm[reg3]) if len(reg3) else np.zeros(0)
        m3 = reg3[b3 >= 3.0]
        L[m3] = 0
        print(f"  chunky frame parts -> frame {area[m2].sum():.1f} mm2 | frame colour behind the frame -> skin "
              f"{area[m3].sum():.1f} mm2", flush=True)
    return L


if __name__ == "__main__":
    z = np.load(sys.argv[1])
    V, F, L, par = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int), np.asarray(z["parent"])
    person_f = np.load(H / "person.npy").astype(int)[par]
    L2 = lock(V, F, L, person_f)
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L2.astype(np.uint8), parent=par)
    print("wrote", sys.argv[2])
