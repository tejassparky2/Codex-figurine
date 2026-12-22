"""Round 6 spot groups on crops (crop.py: the spot's faces + margin, spliced back): a stage per group.
  eyes  (bride) the protect mask becomes the DESIGNED EYE only (eyeprot.py, coordinator decision), then the outer eye
        corners B1 / B4 (black wedge, black triangles, cheek slivers that were protected) are snapped like B3
  beard (groom) G3 beard edge by his left ear, G4 beard | collar
  cuff  (groom) G5 skin spikes into his right cuff
usage: s_spots.py in_dir out_dir GROUP [spot,spot]   (seconds per spot printed and saved in out_dir/GROUP.json)"""
import sys, json, time, shutil
from pathlib import Path
import numpy as np
import r6, crop, eyeprot
from s_hair import run as run_spot

SPOTS = {
    "eyes": {
    },
    "beard": {
        # G3: his left beard edge by the ear: fine serrations along the sculpted beard edge (wiggle 0.15): smoothed on
        # the mesh only (the beard's black area in the 3 mm ball 18.852 -> 18.856 mm2: not shrunk)
        "G3": dict(part="groom", c=(38.6, -12.8, 97.0), half=3.0, ppm=60, yaws=(), elev=0, er=0.2, sm=0.1,
                   s3d=((38.6, -12.8, 97.0), 3.0, 40)),
        # G4: the beard ends on the collar's sculpted top edge.  The sculpt (seen from his left, yaw 45): beard bumps |
        # a smooth neck recess under the beard | the collar's rolled top edge, a step NEARER than the recess | the
        # collar band.  r5u: black over half of the roll on the right, purple over half of the recess on the left.
        # Region seeds: the recess regions black, the roll purple; the line sits in the crease between them.
        "G4": dict(part="groom", c=(34.5, -6.5, 87.8), half=4.0, ppm=60, yaws=(), elev=0, er=0.2, sm=0.1,
                   speck=0.3, a=r6.BLACK, o=[r6.PURPLE], s3d=((34.5, -6.5, 87.8), 5.5, 800)),
    },
    "cuff": {},
}
PARTS = {"eyes": ("bride",), "beard": ("groom",), "cuff": ("groom",)}


def crop_r(sp):
    r = 1.6 * sp["half"]
    if sp.get("s3d"):
        c3, r3, _ = sp["s3d"]; r = max(r, r3 + np.linalg.norm(np.subtract(c3, sp["c"])))
    return r + 2.0


def run_group(d, group, names=None, log=print):
    rep = {}
    for nm, sp in SPOTS[group].items():
        if names and nm not in names:
            continue
        t = time.time()
        box = {}
        def fn(sub, nm=nm, sp=sp):
            s2, box["rep"] = run_spot(sub, nm, sp, str(r6.H / "work"), log=log)
            return s2
        d, dt = crop.on_crop(d, sp["c"], crop_r(sp), fn, log=log)
        rep[nm] = dict(box["rep"], seconds=round(time.time() - t, 1))
    return d, rep


if __name__ == "__main__":
    a = sys.argv; ind, outd, group = Path(a[1]), Path(a[2]), a[3]; outd.mkdir(parents=True, exist_ok=True)
    names = a[4].split(",") if len(a) > 4 else None
    rep = {}; t0 = time.time()
    for part in ("bride", "groom"):
        if part not in PARTS[group]:
            shutil.copy(ind / f"{part}.npz", outd / f"{part}.npz"); continue
        d = r6.load(ind / f"{part}.npz")
        if group == "eyes":
            t = time.time(); p0 = d["protect"].copy()
            d["protect"] = eyeprot.eye_mask(d)
            rep["protect"] = dict(before=int(p0.sum()), after=int(d["protect"].sum()), seconds=round(time.time() - t, 1))
        d, r = run_group(d, group, names); rep.update(r)
        print(part, "edges", r6.edge_stats(d["f"]), "faces", len(d["f"]))
        r6.save(outd / f"{part}.npz", d)
    rep["seconds"] = round(time.time() - t0, 1)
    print(f"{group}: {rep['seconds']} s")
    json.dump(rep, open(outd / f"{group}.json", "w"), indent=1, default=float)
