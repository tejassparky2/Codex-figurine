"""color_r1 stage 2: s1 texture labels + rules, then the Codex contour split (smooth cuts through the triangles,
watertight, surface unchanged).  Rules:
  - dad's watch (texture black on his left wrist) -> ORANGE (owner 2026-12-08, option B: watch orange, plan -45/-15);
  - boy's watch (red -> orange in s1; white dial) -> all orange;
  - boy's mouth box: everything -> skin (the teeth crescent is designed in s3: RULES 4.3, lips skin, no black/pink);
  - dad's mouth box: orange / white -> skin (lips skin; the sculpted moustache + goatee keep their black);
  - dad's eye windows: reset to skin here (s4 designs the eyes on the sculpt, RULES 4.10);
  - black below z 100 outside the watch -> nearest non-black by texture (none expected).
out: work/cs.npz (v, f, l, parent), work/cs_person.npy, work/cs_rgb.npy"""
import sys, subprocess, json
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, job
W = "projects/football_dad_son/color_r1/work/"
CS = "../Codex-figurine/wedding-u1-skill/coloring/contour_split.py"
V, F, rgb = job.base(); L = np.load(W + "labels_s1.npy").astype(np.int64); P = np.load(W + "person.npy")
c = V[F].mean(1); x, y, z = c.T
info = {}
dwatch = (x > -50) & (x < -30) & (z > 66) & (z < 90) & (L == job.BLACK)
L[dwatch] = job.ORANGE; info["dad_watch_faces"] = int(dwatch.sum())
bw = (np.linalg.norm(c - [1.0, -18.0, 70.0], axis=1) < 6.5) & (L == job.WHITE)
L[bw] = job.ORANGE; info["boy_watch_white_to_orange"] = int(bw.sum())
bm = (x > 18) & (x < 34) & (z > 120) & (z < 131) & (y < -24) & (L != job.BLACK) & (P == 1)
info["boy_mouth_to_skin"] = int((bm & (L != job.SKIN)).sum()); L[bm] = job.SKIN
h = job.heads()["person1"]; d = c - h["origin"]; u, v, n = d @ h["right"], d @ h["up"], d @ h["normal"]
D = 13.36
dm = (np.abs(u) < 0.35 * D) & (v > -0.95 * D) & (v < -0.45 * D) & (n > -4) & np.isin(L, [job.ORANGE, job.WHITE])
L[dm] = job.SKIN; info["dad_mouth_to_skin"] = int(dm.sum())
for e in ("eye_l", "eye_r"):
    ic = (h[e]["iris"] - h["origin"]); iu, iv = ic @ h["right"], ic @ h["up"]
    m = (np.abs(u - iu) < 3.6) & (np.abs(v - iv) < 2.0) & (n > -4) & np.isin(L, [job.BLACK, job.WHITE])
    # keep the brow pads (above the lid) black: only reset below iv + 1.5
    m &= v < iv + 1.6
    L[m] = job.SKIN; info[f"dad_{e}_reset"] = int(m.sum())
print(info, flush=True)
np.savez(W + "base.npz", v=V, f=F.astype(np.int32)); np.save(W + "base_l.npy", L.astype(np.uint8))
subprocess.run([sys.executable, CS, W + "base.npz", W + "base_l.npy", W + "cs.npz", "--t-iter", "10"], check=True)
cz = np.load(W + "cs.npz")
np.save(W + "cs_person.npy", P[cz["parent"]].astype(np.int8)); np.save(W + "cs_rgb.npy", rgb[cz["parent"]])
json.dump(info, open(W + "s2.json", "w"), indent=1)
print("cs faces", len(cz["f"]))
