"""Gate autocheck leaks on r6 (gate 2026-12-05: bride 5 strands, groom 1 strand + 1 island, >= 0.5 mm2, undeclared).
  N1  bride: the necklace's right end where it dives under her hair lock (gate view a+0)
  N2  bride: the necklace's back end behind her right ear, under the hair (gate views a-40 / a-90)
      Both: the bead band's ends (which the B5/B6 views, front and 45 deg to her left, see only at grazing angles) were
      gold beads with skin slivers between them -> gold strands in skin and a skin strand in gold.  Fill: a mode filter
      (gold | skin, 3 rounds) then smooth3d (gold vs skin, hair / eye protect held, 150 steps) in a 2 mm ball, on a crop.
NOT changed, reported to the coordinator as designed geometry with measurements (acspot.py, work/g1t_measure.py):
  groom G1t: his right sideburn band (0.74-0.88 mm wide seen from his right, 30-80 deg) seen from the front (a+0) at
      ~52-65 deg: 0.38 mm wide in that view -> a 0.54 mm2 strand.
  groom button 4 (z 64.5, the sculpted dome traced in G6, 6.29 mm2 gold) seen from a+90 past his right hand: 0.531 mm2.
TRIED AND DROPPED: the face-level change autocheck would make (acspot.py --fix, apply_change, 5 views, 3 rounds):
  the views fought each other (bride N1 6,212 face changes for 2,649 net, groom G1t 18,980 for 6,342): a ragged,
  broken sideburn and black / skin chaos at the necklace end.
usage: s_acfix.py in_dir out_dir [spot,spot]"""
import sys, json, time, shutil
from pathlib import Path
import numpy as np
import r6, crop, smooth3d
from s_hair import mode_filter

SPOTS = {
    "N1": dict(part="bride", p=(-14.4, -3.5, 77.8), r=2.0, a=r6.GOLD, b=r6.SKIN, mode=3, it=150),
    "N2": dict(part="bride", p=(-8.3, 2.1, 77.8), r=2.0, a=r6.GOLD, b=r6.SKIN, mode=3, it=150),
}


def run_spot(d, nm, sp, log=print):
    box = {}

    def fn(sub):
        reg = r6.ball(sub["v"], sub["f"], sp["p"], sp["r"]) & np.isin(sub["l"], [sp["a"], sp["b"]])
        sub, box["mode_faces"] = mode_filter(sub, reg, [sp["a"], sp["b"]], rounds=sp["mode"], log=log)
        s2, box["smooth3d"] = smooth3d.smooth(sub, r6.ball(sub["v"], sub["f"], sp["p"], sp["r"]), sp["a"], sp["b"],
                                              iters=sp["it"], log=log)
        V, F, L = s2["v"], s2["f"], s2["l"]
        L2 = r6.clean_specks(V, F, L, r6.ball(V, F, sp["p"], sp["r"]), [sp["a"], sp["b"]], 0.15,
                             keep=s2["protect"] | s2["cap"], log=log)
        box["speck_faces"] = int((L2 != L).sum()); s2 = dict(s2); s2["l"] = L2
        return s2
    t = time.time()
    d, _ = crop.on_crop(d, sp["p"], sp["r"] + 2.5, fn, log=log)
    return d, dict(box, seconds=round(time.time() - t, 1))


if __name__ == "__main__":
    a = sys.argv; ind, outd = Path(a[1]), Path(a[2]); outd.mkdir(parents=True, exist_ok=True)
    names = a[3].split(",") if len(a) > 3 else list(SPOTS)
    rep = {}; t0 = time.time()
    for part in ("bride", "groom"):
        nn = [n for n in names if SPOTS[n]["part"] == part]
        if not nn:
            shutil.copy(ind / f"{part}.npz", outd / f"{part}.npz"); continue
        d = r6.load(ind / f"{part}.npz")
        for nm in nn:
            d, rep[nm] = run_spot(d, nm, SPOTS[nm])
            print(f"  {nm}: {rep[nm]}")
        print(part, "edges", r6.edge_stats(d["f"]), "faces", len(d["f"]))
        r6.save(outd / f"{part}.npz", d)
    rep["seconds"] = round(time.time() - t0, 1)
    print(f"acfix: {rep['seconds']} s")
    json.dump(rep, open(outd / "acfix.json", "w"), indent=1, default=float)
