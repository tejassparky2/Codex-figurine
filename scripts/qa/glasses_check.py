"""glasses_check.py MODEL.npz|PRINT.3mf LABEL [--box x0,x1,y0,y1,z0,z1] [--json OUT.json] : are the glasses strong enough?  (owner 2 Jan 2027 "See how we made previously glasses strong so we have receipy for it")
LABEL = number of the frame colour in the file.  Black frames beside black hair: give --box round the glasses.  Recipe and the table of all printed figurines: docs/GLASSES_RECIPE.md.
PASS = one of the two ways that came through support removal and the parcel:
  A  held everywhere: joined to the face 95 % or more, free stretch 3 mm or less, thinnest place 1.6 mm2 or more (aim for 2.0)
  B  thick frame:     thinnest place 2.7 mm2 or more, free stretch 7 mm or less, joined 85 % or more
Same numbers as scripts/fragile_gate.py (voxel 0.2 mm), only round the glasses: about 15 s."""
import argparse, hashlib, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import fragile_gate as G


def verdict(w):      # w = worst numbers of the whole frame
    a = w["joined"] >= 95 and w["free"] <= 3 and w["section"] >= 1.6; b = w["section"] >= 2.7 and w["free"] <= 7 and w["joined"] >= 85
    return ("A" if a else "B" if b else None)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("model"); p.add_argument("label", type=int); p.add_argument("--box"); p.add_argument("--json"); a = p.parse_args()
    V, F, L = G.load_model(Path(a.model))[:3]
    if a.box: bx = [float(x) for x in a.box.split(",")]
    else:
        q = V[F[L == a.label]].reshape(-1, 3); q = q[q[:, 2] > V[:, 2].min() + .6 * np.ptp(V[:, 2])]
        if not len(q): sys.exit("no frame colour in the upper part of the model: give --box")
        lo, hi = q.min(0) - 4, q.max(0) + 4; bx = [lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]]
    fe = [f for f in G.analyse(V, F, L, vx=.2, box=bx, log=lambda *x: None)[0] if f["label"] == a.label]
    if not fe: print("no thin frame found: the glasses lie on the face everywhere (thinner parts than 1 mm off the body are not listed)"); w = dict(joined=100., free=0., section=12., force=None)
    else:
        for f in fe: print("  at %s  joined %.0f %%  free %.1f mm  thinnest %.2f mm2  breaks at %s N" % (np.round(f["centre"], 0).astype(int).tolist(), f["joined_pct"], f["free_span_mm"], f.get("section_min_mm2") or 12., f.get("lever_break_N") or "-"))
        w = dict(joined=min(f["joined_pct"] for f in fe), free=max(f["free_span_mm"] for f in fe), section=min(f.get("section_min_mm2") or 12. for f in fe), force=min([f["lever_break_N"] for f in fe if f.get("lever_break_N")] or [None], key=lambda x: x if x is not None else 99))
    k = verdict(w); r = dict(model=Path(a.model).as_posix(), sha=hashlib.sha1(Path(a.model).read_bytes()).hexdigest(), at=time.strftime("%Y-%m-%d %H:%M"), worst=w, way=k, ok=bool(k))
    if a.json: Path(a.json).write_text(json.dumps(r, indent=1))
    print("GLASSES", "PASS way " + k if k else "FAIL", w); sys.exit(0 if k else 1)


if __name__ == "__main__": main()
