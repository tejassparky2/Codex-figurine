"""color_v8 stage 2 (port of color_r1/s2_whole.py; src0 + ring patch = skin)
color_r1 stage 2: texture labels (s1, base face order) lifted onto the nath mesh (s0) + face rules, then the Codex
contour split (smooth cuts through the triangles, watertight, surface unchanged).
  - nath faces: gold, person = her; per-face texture rgb for face_trace (nath = gold rgb)
  - mouth box of each head (head frame, D = interocular): black / red / white / gold -> skin (RULES 4.3: closed
    mouths, lips stay skin; her red lipstick in the texture is not printed); her face skin box: red -> skin (the
    bindi and sindoor are designed later, never texture)
out: work/cs.npz (v, f, l, parent -> nath-mesh face), work/cs_person.npy, work/nm_rgb.npy (per nath-mesh face),
     work/frames.json (head frames for face_trace, working frame)
usage: s2_whole.py"""
import sys, json, subprocess
sys.path.insert(0, "projects/couple_green_saree/color_v8")
import numpy as np, v8 as job

W = "projects/couple_green_saree/color_v8/work/"
CS = "../Codex-figurine/wedding-u1-skill/coloring/contour_split.py"
z = np.load(W + "base_nath.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); src = z["src0"]; nath = z["nath"]
s1 = np.load(W + "labels_s1.npy").astype(np.int64)
P0 = np.load(job.H / "seg/person.npy").astype(np.int8); rgb0 = np.load(W + "face_rgb.npy")
ok = src >= 0
# v8: src0 -1 = nath faces (gold) OR the n2 ring-removal patch (skin, hers)
L = np.where(nath, job.GOLD, job.SKIN).astype(np.int64); L[ok] = s1[src[ok]]
P = np.ones(len(F), np.int8); P[ok] = P0[src[ok]]
rgb = np.tile(np.array([255, 204, 51], rgb0.dtype), (len(F), 1)); rgb[~nath] = (222, 164, 133); rgb[ok] = rgb0[src[ok]]
np.save(W + "nm_rgb.npy", rgb); np.save(W + "nm_person.npy", P)

H = job.heads()
frames = {}
c = V[F].mean(1)
for who, pid in (("groom", 0), ("bride", 1)):
    h = H[who]
    eL, eR = np.asarray(h["eye_l"]["iris"], float), np.asarray(h["eye_r"]["iris"], float)
    D = float(np.linalg.norm(eR - eL)); o = (eL + eR) / 2
    R, U, N = (np.asarray(h[k], float) for k in ("right", "up", "normal"))
    frames[who] = {"origin": o.tolist(), "right": R.tolist(), "up": U.tolist(), "normal": N.tolist(),
                   "interocular_mm": D, "eye_l_3d": eL.tolist(), "eye_r_3d": eR.tolist()}
    rel = c - o; u, v, n = rel @ R / D, rel @ U / D, rel @ N
    mine = (P == pid) & ~nath
    mouth = mine & (np.abs(u) < 0.5) & (v > -1.25) & (v < -0.5) & (n > -2.0)
    m = mouth & np.isin(L, [job.BLACK, job.RED, job.WHITE, job.GOLD])
    L[m] = job.SKIN
    print(f"{who}: D {D:.2f} mm; mouth box {mouth.sum()} faces, {m.sum()} -> skin")
    if who == "bride":
        face = mine & (np.abs(u) < 0.95) & (v > -1.6) & (v < 1.4) & (n > -3.0)
        m = face & (L == job.RED)
        L[m] = job.SKIN
        print(f"bride face box: red -> skin {m.sum()} faces")
json.dump(frames, open(W + "frames.json", "w"), indent=1)
np.savez(W + "nm.npz", v=V, f=F.astype(np.int32)); np.save(W + "nm_l.npy", L.astype(np.uint8))
subprocess.run([sys.executable, CS, W + "nm.npz", W + "nm_l.npy", W + "cs.npz", "--t-iter", "10"], check=True)
cz = np.load(W + "cs.npz")
np.save(W + "cs_person.npy", P[cz["parent"]].astype(np.int8))
print("cs faces", len(cz["f"]))
