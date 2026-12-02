"""Round 15, step D.
1. teeth (mom only; on dad the same trim looked worse and was dropped): the white ended on the lower lip line, so the dark gap between the teeth and the lower lip was
   white too and read as a white rim on the lip (r15-mom-4). Now the white is the teeth only: pixels more than 0.22 mm
   below the local tooth surface (max filter 0.9 mm) are taken out, the lower edge follows the tooth tips.
2. r15-girl-4: the stepped hair edge in front of the girl's ear smoothed (0.35 mm); the sculpted wisps stay skin.
3. r15-mom-5: the white piece between the hair tip and the arm IS the top white stripe of the designed plane cuts
   (red neckline band above it), so it stays white; its edge to skin and hair is smoothed (0.35 mm).
usage: python r15_d_misc.py in.npz out.npz"""
import json, sys, numpy as np, cv2
from scipy import ndimage as ndi
import geo, decal, snap, mouth_trace as MT
from s4_hair import relabel, no_new_islands, no_thin_changes, HAIR
PPM, HALF = MT.PPM, MT.HALF

if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    prot, keep, frm0 = z["prot"], z["frm"], z["frm0"]; per = geo.person_of(par)
    frames = json.load(open("mouth_frames.json")); tiles = []
    for nm, e in frames.items():
        if nm != "mom": continue      # tried on dad too: it opened skin wedges between his teeth, so his stay as in round 14
        p = geo.NAMES.index(nm); m = np.load(f"maps/mouth_{nm}.npz"); Hm = m["Hm"].astype(np.float32); T0 = m["seed"]
        k = int(0.9 * PPM) | 1; top = cv2.dilate(cv2.GaussianBlur(Hm, (0, 0), 1.0), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        gap = (top - Hm) > 0.22
        rows = np.array([np.nonzero(T0[:, x])[0].mean() if T0[:, x].any() else 0 for x in range(T0.shape[1])])
        yy = np.mgrid[0:T0.shape[0], 0:T0.shape[1]][0]
        T = T0 & ~(gap & (yy > rows[None, :]))                      # only the lower half: the gap under the teeth
        T = ndi.binary_opening(T, iterations=int(0.12 * PPM))
        lb, kk = ndi.label(T); T = lb == (1 + np.argmax(ndi.sum(T, lb, range(1, kk + 1))))
        T = ndi.gaussian_filter(ndi.binary_fill_holes(T).astype(np.float32), 0.10 * PPM) > 0.5
        print(nm, "teeth white %.1f -> %.1f mm2" % (T0.sum() / PPM ** 2, T.sum() / PPM ** 2), flush=True)
        t = cv2.cvtColor(np.clip(m["grad"] * 80, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for mm, col in ((T0, (255, 120, 0)), (T, (0, 0, 255))):
            cn, _ = cv2.findContours(mm.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(t, cn, -1, col, 1)
        tiles.append(t[350:750, 150:950])
        fm = decal.Frame(e["c"], e["r"], e["u"], e["n"], HALF, PPM, Hm, gate=(-3.0, 0.6)); sd = decal.sdf(T, PPM)

        def vmask(V_, F_, arr):
            mk = np.zeros(len(V_), bool); mk[F_[arr[2] == p].ravel()] = True; return mk
        V, F, (L, par, per, prot, keep, frm0) = decal.apply(V, F, [L, par, per, prot, keep, frm0], fm, vmask, lambda a, b: [fm.s(sd, a, b)], 14.0)
        cen = V[F].mean(1); sel = np.flatnonzero((np.linalg.norm(cen - fm.c, axis=1) < 14.0) & (per == p))
        ok, a, b = fm.on_surface(cen[sel]); dd = np.full(len(sel), 9.0); dd[ok] = fm.s(sd, a[ok], b[ok])
        inside = ok & (dd < 0); ring = ok & (dd >= 0) & (np.abs(a) < 10.5) & (np.abs(b) < 5.0) & (L[sel] == geo.WHITE)
        L[sel[inside]] = geo.WHITE; L[sel[ring]] = geo.SKIN; prot[sel[inside | ring]] = True
    cv2.imwrite("base/teeth_r15.jpg", np.concatenate(tiles, 0))
    # 2. r15-girl-4 (hair edge in front of the girl's ear): two sculpt-led attempts were rejected after looking at them
    #    (a crease cut moved the edge off the strands; a ridge trace painted the ear rim). Only the stepped edge is
    #    smoothed here (0.35 mm); the sculpted wisps in front of the ear stay skin. See REPORT_r15.md.
    # 3. mom's shoulder
    sys.path.insert(0, str(geo.JOB.parents[1] / "scripts"))
    from regularize_labels import smooth_mm
    for name, p, c, rad, labs in [("r15-mom-5", 4, (74.1, -10.6, 86.2), 7.0, [geo.SKIN, geo.WHITE, geo.BLACK]), ("r15-girl-4", 3, (-2.0, -16.8, 61.7), 4.0, [geo.SKIN, geo.BLACK])]:
        c = np.array(c); cen = V[F].mean(1); d = np.linalg.norm(cen - c, axis=1); idx = np.flatnonzero((per == p) & (d < rad + 1.0))
        vid, inv = np.unique(F[idx], return_inverse=True)
        Ls = smooth_mm(V[vid], inv.reshape(-1, 3), L[idx].copy(), 0.35, protect=(prot | frm0)[idx], may_change=(d[idx] < rad), labels_only=labs, log=lambda *a: None)
        print(name, "smoothed faces changed:", int((Ls != L[idx]).sum())); L[idx] = Ls
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=keep, frm0=frm0)
