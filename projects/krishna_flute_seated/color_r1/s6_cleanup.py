"""krishna color_r1 s6 (copy of seated_sweatshirt_mala/color_r1/s6_cleanup.py; tilak box instead of the bindi, 6 labels): the shared colour cleanup (scripts/colour_cleanup.py, PROVEN C9 + memory auto-check-before-sending)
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
# tilak: box round the U in x-z (front projection), from the head frame
_ab = np.array(s4["tilak"]["bottom_ab"]); _o = h["origin"]
for bb in (_ab[1], s4["tilak"]["top_b"]):
    pass
_pts = [_o + a_ * h["right"] + b_ * h["up"] for a_ in (-3.2, 3.2) for b_ in (_ab[1] - 0.6, s4["tilak"]["top_b"] + 0.6)]
_pts = np.array(_pts)
prot.append([_pts[:, 0].min(), _pts[:, 0].max(), _pts[:, 2].min(), _pts[:, 2].max()])
o = h["origin"]; D = h["interocular_mm"]
face = [o[0] - 1.7 * D, o[0] + 1.7 * D, o[2] - 2.2 * D, o[2] + 1.6 * D]
cfg = {"_doc": "krishna_flute_seated color_r1 (written by s6_cleanup.py). Labels 0 skin 1 black 2 white 3 gold 4 yellow 5 green; one person; "
               "working frame 130 mm, front -Y.", "n_labels": 6, "protect_boxes": prot,
       "specks": {"mm2": 0.5, "face_mm2": 1.0, "face_boxes": [face]}}
json.dump(cfg, open(job.W / "cleanup.json", "w"), indent=1)
json.dump({"palette": job.PREVIEW_HEX}, open(job.W / "palette.json", "w"))
nb = len(job.load("base.npz")["f"]); np.save(job.W / "person.npy", np.zeros(nb, np.int8))
# krishna: eye-zone tidy BEFORE the cleanup (the eye windows are protected there): texture lash flicks left beyond the
# designed lash (black, not protected, inside each eye window below the brow line) -> skin
_z = dict(np.load(job.W / "edges.npz")); _V = _z["v"].astype(float); _F = _z["f"].astype(np.int64); _L = _z["l"].astype(np.int64)
_P = np.load(job.W / "edges_protect.npy").astype(bool); _c = _V[_F].mean(1); _q = _c - h["origin"]
_a, _b, _w = _q @ h["right"], _q @ h["up"], _q @ h["normal"]
_tidy = np.zeros(len(_F), bool)
for e in ("eye_l", "eye_r"):
    ia, ib = s4["eyes"][e]["iris_centre_ab"]
    _tidy |= (np.abs(_a - ia) < 4.2) & (_b > ib - 1.6) & (_b < ib + 1.45) & (_w > -6) & (_L == job.BLACK) & ~_P
_A = job.areas(_V, _F)
print("eye-zone tidy black->skin mm2", round(float(_A[_tidy].sum()), 3))
_L[_tidy] = job.SKIN; _z["l"] = _L.astype(np.uint8); np.savez(job.W / "edges.npz", **_z)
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
