"""color_r1: writes cleanup.json for scripts/colour_cleanup.py from this job's head frames and designs (no typed
model numbers in the config by hand).  Protect boxes (front-projected [x0, x1, z0, z1]): both eye windows of each
person, the bindi, the sindoor, the nath.  Specks: < 0.5 mm2 anywhere, < 1.0 mm2 in the face boxes.
Labels 0 skin 1 black 2 white 3 gold 4 green 5 red; person 0 him, 1 her.
usage: s6_cleanup_cfg.py out.json"""
import sys, json
import numpy as np

W = "projects/couple_green_saree/color_v8/work/"
fr = json.load(open(W + "frames.json")); de = json.load(open(W + "design.json")); na = json.load(open(W + "nath.json"))
prot, faces = [], []
for who, (hx, hz) in (("groom", (2.9, 1.7)), ("bride", (2.4, 1.5))):
    h = fr[who]
    for e in ("eye_l_3d", "eye_r_3d"):
        p = h[e]; prot.append([p[0] - hx, p[0] + hx, p[2] - hz, p[2] + hz])
    o = h["origin"]; D = h["interocular_mm"]
    faces.append([o[0] - 1.6 * D, o[0] + 1.6 * D, o[2] - 2.0 * D, o[2] + 1.6 * D])
b = de["bindi"]["centre_xyz"]; prot.append([b[0] - 0.7, b[0] + 0.7, b[2] - 0.7, b[2] + 0.7])
o = np.asarray(fr["bride"]["origin"]); U = np.asarray(fr["bride"]["up"])
va, vb = de["sindoor"]["v"]
s0, s1 = o + U * va, o + U * vb
prot.append([min(s0[0], s1[0]) - 0.8, max(s0[0], s1[0]) + 0.8, s0[2] - 0.5, s1[2] + 0.5])
c = np.asarray(na["centres"]); r = 1.2   # v8: beads + head + pearl lie within 1.2 mm of the bead centres
prot.append([c[:, 0].min() - r, c[:, 0].max() + r, c[:, 2].min() - r, c[:, 2].max() + r])
cfg = {"_doc": "couple_green_saree color_v8 (written by s6_cleanup_cfg.py). Labels 0 skin 1 black 2 white 3 gold 4 green "
               "5 red; person 0 him, 1 her; working frame 200 mm, front -Y.",
       "n_labels": 6, "protect_boxes": prot,
       "specks": {"mm2": 0.5, "face_mm2": 1.0, "face_boxes": faces}}
json.dump(cfg, open(sys.argv[1], "w"), indent=1)
print(f"{len(prot)} protect boxes, {len(faces)} face boxes")
