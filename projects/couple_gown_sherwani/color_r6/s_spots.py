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
        # B1: her right temple / outer eye corner (released from the old protect window): the black wedge and triangles
        # above the lash spikes, the skin slivers in the hair and the hidden edge under the hair lock
        "B1": dict(part="bride", c=(-16.5, -15.5, 94.5), half=3.5, ppm=60, yaws=(), elev=0, er=0.2,
                   sm=0.1, speck=1.0, s3d=((-17.0, -15.0, 94.2), 3.0, 400), thin=[(0, 0.4, r6.SKIN, r6.BLACK)]),
        # B1s: the 0.1-0.2 x 1.5 mm skin streak on the hair lock above her right eye (r5.B1 'eye-corner streak' only
        # judged 0.25 mm of it); released from the old protect window -> black
        "B1s": dict(part="bride", c=(-15.1, -21.6, 96.9), half=1.6, ppm=80, yaws=(), elev=0, er=0.2, sm=0.1,
                    speck=0.3, thin=[(0, 0.4, r6.SKIN, r6.BLACK), (35, 0.4, r6.SKIN, r6.BLACK)]),
        # B4: her left cheek between the outer lash spikes and the hair lock: sawtooth teeth and slivers
        "B4": dict(part="bride", c=(2.9, -7.2, 90.2), half=2.5, ppm=60, yaws=(), elev=0, er=0.2,
                   sm=0.1, speck=1.0, s3d=((2.9, -7.2, 90.2), 1.8, 150)),
    },
    "beard": {
        # G3: his left beard edge by the ear: fine serrations along the sculpted beard edge (wiggle 0.15): smoothed on
        # the mesh only (the beard's black area in the 3 mm ball 18.852 -> 18.856 mm2: not shrunk)
        "G3": dict(part="groom", c=(38.6, -12.8, 97.0), half=3.0, ppm=60, yaws=(), elev=0, er=0.2, sm=0.1,
                   s3d=((38.6, -12.8, 97.0), 3.0, 40)),
        # G4: the black | purple line under his beard (his left).  The sculpt (seen from his left): beard bumps | a smooth
        # neck recess under the beard | the collar's rolled top edge, a step nearer than the recess | the collar band.
        # r5u: purple over the lower half of the recess on his front-left, black over the roll on his left side, with a
        # step (notch) between.  Kept where r5 put it (r5.G6 collar / r5.S3 neck flap fixtures) and smoothed on the
        # mesh: r 5.5 mm, 800 steps (r 4 / 150: wiggle 0.34; 4 / 300: 0.31; 5 / 400: 0.22; 5.5 / 800: clean).
        # Sculpt-true variant G4s (recess black, roll purple by region seeds, yaw 45): clean line on the roll's top edge
        # but r5.G6 collar 1.06 mm2 black (its 1 mm circle reaches the recess) and r5.S3 0 % black: coordinator decision.
        "G4": dict(part="groom", c=(34.5, -6.5, 87.8), half=4.0, ppm=60, yaws=(), elev=0, er=0.2, sm=0.1,
                   speck=0.3, a=r6.BLACK, o=[r6.PURPLE], s3d=((34.5, -6.5, 87.8), 5.5, 800),
                   # the notch where the line steps from the beard bottom to the roll: one designed curve (Hermite,
                   # through the line 0.35 mm beyond each end) seen from his left (yaw 40), 1.6 mm wide
                   notch=((33.6, -6.9, 88.1), 40, 1.6, 150, -0.7, 0.9)),
        # tried: + purple spikes < 0.3 mm seen from the front (left of the notch, hidden from the notch view) -> black
        # (thin_after): they are sculpted fins, flipping their front faces left 153 boundary fragments (r6.G4 FAIL);
        # the speck pass then flipped them back unless kept: dropped
    },
    "beard_s": {
        "G4s": dict(part="groom", c=(34.5, -6.5, 87.8), half=4.0, ppm=60, yaws=(45,), elev=0, er=(0.3, 0.3), sm=0.1,
                    speck=0.3, a=r6.BLACK, o=[r6.PURPLE],
                    seeds=[((32.35, -8.58, 87.79), r6.BLACK), ((33.5, -7.6, 88.3), r6.BLACK),
                           ((35.13, -4.99, 89.13), r6.BLACK), ((36.0, -3.49, 89.8), r6.BLACK),
                           ((33.2, -7.3, 87.4), r6.PURPLE), ((36.0, -5.88, 88.46), r6.PURPLE),
                           ((37.07, -4.6, 89.12), r6.PURPLE)]),
    },
    "cuff": {
        # G5: his right hand coming out of the sleeve cuff: the skin of the fingers' undersides ran down onto the cuff's
        # inside (purple) as spikes.  smooth3d on the mesh (skin indicator diffused, purple and the rim held, cut at the
        # zero level) + specks < 0.5 mm2.  TRIED AND DROPPED: a view snap (front + Look yaw 35) on the crease image:
        # purple slivers into the hand, wiggle 0.88 rad/mm.
        "G5": dict(part="groom", c=(15.8, -6.5, 63.9), half=2.5, ppm=80, yaws=(), elev=0, er=0.2,
                   sm=0.1, speck=0.5, a=r6.SKIN, o=[r6.PURPLE], s3d=((15.5, -6.5, 63.9), 3.0, 250)),
    },
}
PARTS = {"eyes": ("bride",), "beard": ("groom",), "beard_s": ("groom",), "cuff": ("groom",)}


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
