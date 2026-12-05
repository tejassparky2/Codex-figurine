"""Round 8 chain (owner circles 2026-12-05 night: circles_r8/owner_groom_face.jpg, owner_bride_face_v2.jpg): r7 out -> r8 out.
usage: python s8.py IN_DIR OUT_DIR [bride|groom ...]      (run from color_r8, PYTHONPATH=../../..;../../../scripts)

Every spot works on a crop and is spliced back (crop.on_crop refuses if the crop border changed).  The spot code is in
g8_spots.py (G1..G5, B1..B5) and g8_moustache.py (G6); each function's docstring says what was found and why.

groom
  g1  his right brow tail (G1): the brow grown out to the sculpted tail (crease watershed, R 2.8 mm)
  g2  his right upper lash, inner part (G2): lash grown to the outer crease of the sculpted lash band (eye mode)
  g3  his left eye inner corner (G3): sclera white grown to the eyeball/lid groove, only ON the fitted eyeball
  g4  his left ear front (G4): the skin notch between sideburn and ear filled along the sculpted edge
  g5  his right cheek sideburn (G5): the sculpted hair rim (texture energy) painted black: hair joins beard solidly
  g6  moustache (G6): designed band (T 1.45 mm mid, 1.0 at the ends, nose-crease snap), lips stay skin
bride
  b1  her right eye lower inner corner (B1): lid-wall white trimmed to the eyeball/lid groove (sphere level set)
  b2  her left eye lower outer corner (B2): the same trim on the left eye
  b5  her right mouth corner (B5): teeth crescent extended along the slit to the corner, top edge on the lip crease
  b4  neckline V right arm / strap edge, her left (B4): gold|skin edge snapped onto the sculpted V / strap crease
  b3  neckline cape edge under the curl, her right (B3): the skin wedge ON the cape filled gold to the band's foot valley
"""
import sys, os, json, time
import numpy as np
import r6, crop
import g8_spots as S
import g8_moustache as GM


def step(T, name, d, c, r, fn, log):
    t = time.time()
    box = {}

    def f(s):
        s2, info = fn(s)
        box["info"] = info
        return s2
    d, _ = crop.on_crop(d, tuple(float(x) for x in c), r, f, log=log)
    T[name] = round(time.time() - t, 1)
    return d, box.get("info")


def groom_chain(d, log=print):
    T, rep = {}, {}
    d, rep["g1"] = step(T, "g1", d, S.G1_C, 7.0, lambda s: S.g1(s, log=log), log)
    d, rep["g2"] = step(T, "g2", d, (21.0, -12.9, 103.8), 9.0, lambda s: S.g2(s, log=log), log)
    d, rep["g3"] = step(T, "g3", d, (28.4, -15.4, 103.2), 8.0, lambda s: S.g3(s, log=log), log)
    d, rep["g4"] = step(T, "g4", d, S.G4N_C, 7.0, lambda s: S.g4(s, log=log), log)
    d, rep["g5"] = step(T, "g5", d, S.G5_C, 9.0, lambda s: S.g5(s, log=log), log)
    d, rep["g6"] = step(T, "g6", d, GM.C, 16.0, lambda s: GM.run(s, log=log), log)
    rep["T"] = T
    return d, rep


def bride_chain(d, log=print):
    T, rep = {}, {}
    d, rep["b1"] = step(T, "b1", d, S.BRIDE_EYES["R"], 8.0, lambda s: S.b1(s, log=log), log)
    d, rep["b2"] = step(T, "b2", d, S.BRIDE_EYES["L"], 8.0, lambda s: S.b2(s, log=log), log)
    d, rep["b5"] = step(T, "b5", d, S.B5_C, 8.0, lambda s: S.b5(s, log=log), log)
    d, rep["b4"] = step(T, "b4", d, (-3.9, -3.3, 72.6), 12.0, lambda s: S.b4(s, log=log), log)
    d, rep["b3"] = step(T, "b3", d, S.B3W_C, 9.0, lambda s: S.b3(s, log=log), log)
    rep["T"] = T
    return d, rep


if __name__ == "__main__":
    ind, outd = sys.argv[1], sys.argv[2]
    parts = sys.argv[3:] or ["bride", "groom"]
    os.makedirs(outd, exist_ok=True); os.makedirs("work", exist_ok=True)
    for p in parts:
        t0 = time.time()
        d = r6.load(f"{ind}/{p}.npz")
        nf0 = len(d["f"])
        d, rep = (bride_chain if p == "bride" else groom_chain)(d)
        r6.save(f"{outd}/{p}.npz", d)
        rep["faces"] = [nf0, len(d["f"])]; rep["total_s"] = round(time.time() - t0, 1)
        rep["edge_stats"] = r6.edge_stats(d["f"])
        json.dump(rep, open(f"work/s8_{p}.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
        print(p, "done", rep["total_s"], "s", rep["faces"], rep["edge_stats"])
    for p in ["bride", "groom"]:
        if p not in parts and not os.path.exists(f"{outd}/{p}.npz"):
            import shutil; shutil.copy(f"{ind}/{p}.npz", f"{outd}/{p}.npz")
