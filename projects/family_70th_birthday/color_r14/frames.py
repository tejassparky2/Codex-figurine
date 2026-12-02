"""Glasses frames as objects: the big connected pieces of frame colour on each glasses wearer's head, after taking
away anything lying on the eyeball / lids. Saves frame mask per PRINTABLE parent face is not possible (cuts), so we
save a KD-tree-free rule: frame faces of the given mesh -> out/frame_<name>.npy (bool per face of the input mesh)."""
import json, sys, numpy as np
import geo
GL = {0: ((-84.0, -40.0, 106.0, 126.0), geo.BLACK), 1: ((-44.0, -4.0, 97.0, 117.0), geo.BLACK), 5: ((28.0, 58.0, 69.0, 85.0), geo.LBLUE)}

def frame_mask(V, F, L, per):
    fr = json.load(open(geo.H / "eye_frames.json")); cen = V[F].mean(1); N, A = geo.normals(V, F)
    out = np.zeros(len(F), bool)
    for p, ((x0, x1, z0, z1), col) in GL.items():
        m = (per == p) & (L == col) & (cen[:, 0] > x0) & (cen[:, 0] < x1) & (cen[:, 2] > z0) & (cen[:, 2] < z1)
        for nm, e in fr.items():
            if not nm.startswith(geo.NAMES[p]): continue
            rad = np.linalg.norm(cen - np.array(e["sc"]), axis=1) - e["sr"]
            m &= ~((rad < 1.6) & (np.linalg.norm(cen - np.array(e["c"]), axis=1) < 7.0))
        comp, n = geo.components(F, m)
        ar = np.bincount(comp[m], weights=A[m], minlength=n)
        big = np.flatnonzero(ar > 100.0)
        print(geo.NAMES[p], "frame pieces mm2:", np.round(np.sort(ar)[::-1][:6], 1))
        out |= np.isin(comp, big)
    return out

if __name__ == "__main__":
    V, F, L, par = geo.load(sys.argv[1] if len(sys.argv) > 1 else None); per = geo.person_of(par)
    fm = frame_mask(V, F, L, per); np.save("out/frame_base.npy", fm)
    import rt, cv2
    sc = rt.Scene(V=V, F=F, L=np.where(fm, 6, np.where(L == 1, 1, 0)))
    tiles = [rt.label(sc.shot(rt.HEADS[n][:3], rt.HEADS[n][3] * 0.6, yaw, 0, 900)[0], n) for n in ("grandpa", "grandma", "boy") for yaw in (-50, 0, 50)]
    cv2.imwrite("base/frames.jpg", rt.grid(tiles, 3))
