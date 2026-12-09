"""color_r1 s6: the shared colour cleanup (scripts/colour_cleanup.py, PROVEN C9 + memory auto-check-before-sending)
driven by this job's cleanup.json, written here from the head frame and the s4 designs (no hand-typed model numbers):
protect boxes = both eye windows + the bindi (front-projected x-z); specks < 0.5 mm2 anywhere, < 1.0 mm2 in the face box.
Then autocheck (six views) with the designed-feature protect mask, never --fix (it wrecked eyes before).
in : work/edges.npz, work/edges_protect.npy      out: work/clean.npz, work/cleanup.json, work/clean.autocheck.json
usage: s6_cleanup.py"""
import sys, json, subprocess
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job

h = job.head(); s4 = json.load(open(job.W / "s4.json"))
prot = []
for e in ("eye_l", "eye_r"):
    p = np.asarray(h[e]["iris"], float)
    prot.append([p[0] - 5.2, p[0] + 5.2, p[2] - 2.6, p[2] + 2.6])
b = s4["bindi"]["centre"]; r = s4["bindi"]["r_mm"] + 0.5
prot.append([b[0] - r, b[0] + r, b[2] - r, b[2] + r])
o = h["origin"]; D = h["interocular_mm"]
face = [o[0] - 1.7 * D, o[0] + 1.7 * D, o[2] - 2.2 * D, o[2] + 1.6 * D]
cfg = {"_doc": "seated_sweatshirt_mala color_r1 (written by s6_cleanup.py). Labels 0 skin 1 black 2 white 3 red; one person; "
               "working frame 130 mm, front -Y.", "n_labels": 4, "protect_boxes": prot,
       "specks": {"mm2": 0.5, "face_mm2": 1.0, "face_boxes": [face]}}
json.dump(cfg, open(job.W / "cleanup.json", "w"), indent=1)
json.dump({"palette": job.PREVIEW_HEX}, open(job.W / "palette.json", "w"))
nb = len(job.load("base.npz")["f"]); np.save(job.W / "person.npy", np.zeros(nb, np.int8))
py = sys.executable
r = subprocess.run([py, str(job.ROOT / "scripts/colour_cleanup.py"), str(job.W / "edges.npz"), str(job.W / "clean.npz"),
                    "--config", str(job.W / "cleanup.json"), "--person", str(job.W / "person.npy")],
                   capture_output=True, text=True)
print(r.stdout[-3000:], r.stderr[-3000:])
# the protect mask is per face of edges.npz; colour_cleanup keeps the mesh, so it stays valid for clean.npz
r = subprocess.run([py, str(job.ROOT / "scripts/autocheck.py"), str(job.W / "clean.npz"), "--palette",
                    str(job.W / "palette.json"), "--protect", str(job.W / "edges_protect.npy"),
                    "--report", str(job.W / "clean.autocheck.json"), "--sheet", str(job.W / "autocheck_sheet")],
                   capture_output=True, text=True)
print(r.stdout[-4000:], r.stderr[-2000:])
