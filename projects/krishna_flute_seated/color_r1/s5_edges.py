"""krishna color_r1 s5 (copy of seated_sweatshirt_mala/color_r1/s5_edges.py): designed smooth edges on every two-colour boundary (PROVEN C5 + B4: "csmooth every designed band edge
by default"; couple_green_saree r1c c5_polish.py method).  csmooth (projects/couple_gown_sherwani/color_r7/csmooth.py,
imported read-only): each boundary chain is Gaussian-smoothed along its arc length and re-cut conformingly along the
smoothed curve, so a crease-traced edge stays within ~0.1 mm of its crease but loses the 1-2 triangle sawtooth.
Designed + protected faces (eyes, lash, brows, moustache, bindi from s4) and the base cap never change.
sigma: 0.4 mm on hair edges (skin|black, black|white), 0.3 mm elsewhere (neckline rib, mala beads and string).
in : work/face.npz + work/face_protect.npy        out: work/edges.npz (+ .json), work/edges_protect.npy
usage: s5_edges.py"""
import sys, json, time
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job
R6 = job.ROOT / "projects/couple_gown_sherwani/color_r6"; R7 = job.ROOT / "projects/couple_gown_sherwani/color_r7"
sys.path.insert(0, str(R6)); sys.path.insert(0, str(R7))
import r6, csmooth  # noqa: E402

MIN_LEN, SPECK = 1.0, 0.05
SIG = {(0, 1): 0.4, (1, 2): 0.4}
t0 = time.time()
z = job.load("face.npz"); par = z["parent"].astype(np.int64)
cap = job.load("base.npz")["cap"].astype(bool)
d = {"v": z["v"].astype(np.float64), "f": z["f"].astype(np.int64), "l": z["l"].astype(np.int16),
     "cap": cap[par], "src": par, "protect": np.load(job.W / "face_protect.npy").astype(bool)}
L = d["l"]; fa, fb = r6.adjacency(d["f"]); m = L[fa] != L[fb]
pairs = [tuple(int(x) for x in p) for p in np.unique(np.sort(np.stack([L[fa][m], L[fb][m]], 1), 1), axis=0)]
rep = {"pairs": {}}; n0 = len(d["f"])
for (x, y) in pairs:
    t = time.time(); sg = SIG.get((x, y), 0.3)
    may = ~d["protect"] & ~d["cap"]
    d, info = csmooth.smooth_line(d, may, x, y, sigma=sg, band=0.45, min_len=MIN_LEN, speck=SPECK, name=f"{x}-{y}",
                                  artefact=SPECK)
    ch = info.get("chains", [])
    rep["pairs"][f"{job.NAMES[x]}-{job.NAMES[y]}"] = {
        "sigma": sg, "chains": len(ch) if isinstance(ch, list) else ch,
        "max_dev": max([c["max_dev"] for c in ch], default=0) if isinstance(ch, list) else None,
        "to_a_mm2": info.get("to_a_mm2"), "to_b_mm2": info.get("to_b_mm2"), "faces_added": info.get("faces_added"),
        "s": round(time.time() - t, 1)}
    print(f"pair {x}-{y}: {rep['pairs'][f'{job.NAMES[x]}-{job.NAMES[y]}']}", flush=True)
oe, nm = r6.edge_stats(d["f"])
rep["_mesh"] = {"faces_in": n0, "faces_out": len(d["f"]), "open_edges": oe, "nonmanifold": nm,
                "seconds": round(time.time() - t0, 1)}
np.savez(job.W / "edges.npz", v=d["v"], f=d["f"].astype(np.int32), l=d["l"].astype(np.uint8), parent=d["src"])
np.save(job.W / "edges_protect.npy", d["protect"])
json.dump(rep, open(job.W / "edges.json", "w"), indent=1, default=str)
print(json.dumps(rep["_mesh"]))
