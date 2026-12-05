"""Apply a B1 variant to out/bride.npz through crop.on_crop; check r6.B1 on the result; render.
usage: run.py VARIANT [save_dir]"""
import sys, time, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H)); sys.path.insert(0, str(H / "work" / "b1k"))
import r6, crop
import exp, views

def variant_a(sub, log=print):
    r, cs = exp.chain(sub); c = cs[0]
    s2, info = exp.plane_cut(sub, c["P"][0], c["P"][-1], c["n"], poly=c["P"], log=log)
    return s2

VARS = {"a": variant_a}


def zoom(var, p, half, yaws, elev=0, name="z"):
    d0 = r6.load(H / "out" / "bride.npz")
    d1, dt = crop.on_crop(d0, exp.C, 5.0, VARS[var], log=lambda *a: None)
    views.views(d0, d1, str(H / "work" / "b1k" / f"{name}_{var}.jpg"), [(p, half, yaws, elev)], W=360)
    return d0, d1

CEND = np.array([-15.62, -15.76, 92.76])

def variant_b(sub, log=print):
    r, cs = exp.chain(sub); c = cs[0]
    s2, info = exp.plane_cut(sub, c["P"][0], c["P"][-1], c["n"], poly=c["P"], log=log)
    s3, info = exp.envelope(s2, CEND, c["n"], log=log, dbg=str(H / "work" / "b1k" / "env_b.png"))
    return s3

VARS["b"] = variant_b

def surf(sub, x, z, n=np.array([0, -1.0, 0])):
    cen = sub["v"][sub["f"]].mean(1)
    m = (np.abs(cen[:, 0] - x) < 0.03) & (np.abs(cen[:, 2] - z) < 0.03)
    i = np.flatnonzero(m)[np.argmax(cen[m] @ n)]
    return cen[i]

def variant_c(sub, log=print):
    s3 = variant_b(sub, log)
    c2 = np.array([-15.376, -15.421, 92.985])   # the sliver (front view): skin faces on a steep wall facing +x
    log(f"    sliver centre {np.round(c2, 3).tolist()}")
    s4, info = exp.envelope(s3, c2, np.array([0, -1.0, 0]), rad=0.3, r_open=0, r_close=0.04, log=log, dbg=str(H / "work" / "b1k" / "env_c.png"))
    return s4

VARS["c"] = variant_c


def main():
    t0 = time.time(); var = sys.argv[1]
    d0 = r6.load(H / "out" / "bride.npz")
    d1, dt = crop.on_crop(d0, exp.C, 5.0, VARS[var])
    sub = exp.crop(d1)
    exp.check(sub, ("r6.B1",))
    print("edges", r6.edge_stats(d1["f"]), "faces", len(d0["f"]), "->", len(d1["f"]))
    sp = [((-17.0, -15.0, 94.0), 3.0, (0, 35, -20, -35, -50), 0), ((-16.8, -15.2, 94.2), 1.6, (0, 35, -20, -35, -50), 0),
          ((-17.0, -15.0, 94.0), 3.0, (0, 35, -20, -35, -60), -45)]
    views.views(d0, d1, str(H / "work" / "b1k" / f"run_{var}.jpg"), sp, W=300)
    if len(sys.argv) > 2:
        od = Path(sys.argv[2]); od.mkdir(parents=True, exist_ok=True); r6.save(od / "bride.npz", d1)
    print(f"{time.time() - t0:.1f} s")


BACK = 0.5

def variant_d(sub, log=print):
    r, cs = exp.chain(sub); c = cs[0]
    S, E, n = c["P"][0], c["P"][-1], c["n"]
    S2, walked = exp.boundary_from(sub, S, E, BACK)
    log(f"    S' {np.round(S2, 3).tolist()} ({BACK} mm down the strand edge from S)")
    s2, info = exp.plane_cut2(sub, S2, E, n, [c["P"], walked], log=log)
    s3, info = exp.envelope(s2, CEND, n, log=log)
    s4, info = exp.envelope(s3, np.array([-15.376, -15.421, 92.985]), np.array([0, -1.0, 0]), rad=0.3, r_open=0,
                            r_close=0.04, log=log)
    return s4

VARS["d"] = variant_d


if __name__ == "__main__":
    main()
