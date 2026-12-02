"""Family 70th: after crease_snap (Codex wedding-u1-skill/coloring/crease_snap.py, edges onto the sculpt), put back the
rules that must win: each person's own colours, protected details, mom's stripes as straight horizontal bands taken
from her FRONT in the art-corrected labels, grandma's straight hem top.
in: labels_snap.npy, labels_clean.npy, labels_art.npy, person.npy, views/clean_protect.npy, views/straight_cuts.json
out: labels_final.npy, views/straight_cuts.json (stripe runs from the front)
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6], 5: [0, 1, 2, 3, 8]}
ALLOW = np.zeros((6, 10), bool)
for p, cs in OWN.items():
    ALLOW[p, cs] = True
RED, WHITE, GOLD = 6, 2, 7
z = np.load(H / "printable.npz"); V, F = z["v"], z["f"].astype(np.int64)
c = V[F].mean(1); zz = c[:, 2]
nrm, area = meshops.face_normals_areas(V, F)
person = np.load(H / "person.npy").astype(int)
clean = np.load(H / "labels_clean.npy").astype(int)
lab = np.load(H / "labels_snap.npy").astype(int)
prot = np.load(H / "views" / "clean_protect.npy")
cuts = json.loads((H / "views" / "straight_cuts.json").read_text())
bad = ~ALLOW[person, lab] | prot
print(f"crease snap: {(lab != clean).sum()} faces moved; {bad.sum()} reverted (other person's colour or protected)")
lab[bad] = clean[bad]
# mom's stripes from her front (art-corrected labels): red share per 0.1 mm of height, faces facing the camera
art = np.load(H / "labels_art.npy").astype(int)
Z0, Z1 = 56.0, 92.0
fm = (person == 4) & np.isin(art, [RED, WHITE]) & (zz > Z0) & (zz < Z1) & (nrm[:, 1] < -0.3)
zb = np.arange(Z0, Z1, 0.1)
idx = np.clip(((zz[fm] - Z0) / 0.1).astype(int), 0, len(zb) - 1)
r = np.bincount(idx, weights=area[fm] * (art[fm] == RED), minlength=len(zb))
a = np.bincount(idx, weights=area[fm], minlength=len(zb))
band = gaussian_filter1d(r, 1.5) / np.maximum(gaussian_filter1d(a, 1.5), 1e-9) > 0.5
runs, st = [], 0
for i in range(1, len(band) + 1):
    if i == len(band) or band[i] != band[st]:
        runs.append([round(Z0 + st * 0.1, 2), round(Z0 + i * 0.1, 2), bool(band[st])]); st = i
LOW_F, LOW_B = 56.2, 56.2      # one straight hem all round (art); a front/back split stepped raggedly at her sides                            # top's hem: 56.2 at her front, 57.1 at her back
runs = [r_ for r_ in runs if r_[1] > LOW_F]
runs[0][0] = LOW_F
low = np.where(c[:, 1] < -2, LOW_F, LOW_B)
mt = (person == 4) & np.isin(lab, [RED, WHITE]) & (zz >= low) & (zz < Z1)
for z0, z1, is_red in runs:
    s = mt & (zz >= z0) & (zz < z1)
    lab[s] = RED if is_red else WHITE
print("mom's stripes (front, all round):", " ".join(f"{a_:.1f}-{b_:.1f}{'R' if t else 'w'}" for a_, b_, t in runs))
top = cuts["grandma_hem_top"]
k = (person == 1) & np.isin(lab, [RED, GOLD]) & (zz > top - 3) & (zz < top + 3)
lab[k] = np.where(zz[k] < top, GOLD, RED)
# grandma's kurta showing in thin gaps between the girl's hair strands (fused): the slivers join the girl as hair
from scipy.spatial import cKDTree
gh = (person == 3) & (lab == 5)
cand = (person == 1) & (lab == RED) & (c[:, 0] > -12) & (zz > 50) & (zz < 82)
d, _ = cKDTree(c[gh]).query(c[cand], distance_upper_bound=2.0)
mv = np.flatnonzero(cand)[d < 1.5]
person[mv] = 3; lab[mv] = 5
np.save(H / "person.npy", person.astype(np.int8))
print(f"grandma's kurta slivers between the girl's hair strands -> girl's hair: {len(mv)} faces ({area[mv].sum():.1f} mm2)")
# girl's T-shirt hem: one straight line where her pink meets the white trousers (front median)
PINK_, WHITE_ = 9, 2
gp_ = (person == 3) & np.isin(lab, [PINK_, WHITE_]) & (zz > 25) & (zz < 40)
d_ = np.zeros(len(F), bool)
import meshops as _mo
fa_, fb_, _e = _mo.face_adjacency(F, len(V))
bd = gp_[fa_] & gp_[fb_] & (lab[fa_] != lab[fb_]) & (nrm[fa_, 1] < -0.3)
hem_g = float(np.median(np.r_[zz[fa_[bd]], zz[fb_[bd]]])) if bd.any() else 31.0
lab[gp_] = np.where(zz[gp_] >= hem_g, PINK_, WHITE_)
cuts["girl_hem"] = hem_g
print(f"girl's T-shirt hem straight at z {hem_g:.2f}")
cuts["mom_stripe_runs"] = runs
cuts["mom_stripes"] = [r_[0] for r_ in runs[1:]]
cuts["mom_low"] = [LOW_F, LOW_B]
(H / "views" / "straight_cuts.json").write_text(json.dumps(cuts))
# owner 2026-12-01: "All hair black except elders" -> mom's and the girl's dark brown prints black
hb = np.isin(person, [3, 4]) & (lab == 5)
print(f"hair black (mom, girl): {hb.sum()} faces ({area[hb].sum():.0f} mm2)")
lab[hb] = 1
# specs locked to the glasses object (thin-shell test, as on family #00025)
sys.path.insert(0, str(H))
from frames_lock import lock  # noqa: E402
lab = lock(V, F, lab, person, z["body"])
np.save(H / "labels_final.npy", lab.astype(np.uint8))
print("wrote labels_final.npy")
