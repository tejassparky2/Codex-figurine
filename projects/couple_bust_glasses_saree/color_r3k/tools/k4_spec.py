"""k4_spec.py TRACE.pkl OUTDIR: write the two eye specs (k4_eye_l.json, k4_eye_r.json) for scripts/beard_outline.py.
Coordinates = each eye's front frame (origin = the eye point of frames.json, mm; see k3_probe.py pictures).
Iris = the sculpted disc fitted by eye_opening.iris_discs (same radius both eyes).  Lid lines = control points read
off the clay probes (upper = bottom of the lid margin band, lower = inside of the lower lid rim), splined; the
corners stay pointed because the two lid lines are splined separately and joined.
Order per eye (beard_outline tests 'from' on the ORIGINAL labels, later regions win): old lash/iris black outside
the new lash -> skin; opening white; white outside the opening -> skin; lash solid black (after white_out, or the
old white under the new lash turns skin: 0.1 mm skin line, first try); iris (disc clipped by the opening: paints white only) black."""
import sys, json, pickle
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
import eye_opening as EO, beard_outline as BO
d = pickle.load(open(sys.argv[1], "rb")); out = Path(sys.argv[2])
DD = dict(zip(("l", "r"), EO.iris_discs(d["tr"]["l"], d["tr"]["r"])))
P = {
 "l": dict(   # viewer-left eye (her right): outer corner at the left
  upper=[[-3.9, 0.45], [-3.5, 0.62], [-3.0, 0.85], [-2.5, 1.05], [-2.0, 1.2], [-1.5, 1.28], [-1.0, 1.25], [-0.5, 1.12], [0, 0.95], [0.5, 0.72], [1.0, 0.42], [1.3, 0.18], [1.5, -0.02], [1.65, -0.22]],
  lower=[[1.65, -0.22], [1.2, -0.26], [0.5, -0.32], [-0.5, -0.38], [-1.5, -0.4], [-2.2, -0.33], [-2.8, -0.18], [-3.3, 0.08], [-3.65, 0.28], [-3.9, 0.45]],
  top=[[1.65, -0.22], [1.3, 0.32], [1.0, 0.62], [0.5, 1.0], [0, 1.3], [-0.5, 1.52], [-1.0, 1.7], [-1.5, 1.78], [-2.0, 1.74], [-2.5, 1.62], [-3.0, 1.45], [-3.5, 1.25], [-4.0, 1.0], [-4.5, 0.78]],
  under=[[-4.5, 0.78], [-4.2, 0.58], [-3.9, 0.45]], box=[-5.4, 2.7, -1.05, 2.8], window=[-5.8, 3.2, -1.6, 3.1]),
 "r": dict(   # viewer-right eye (her left): outer corner at the right
  upper=[[1.5, -0.12], [1.3, 0.1], [1.0, 0.32], [0.5, 0.55], [0, 0.7], [-0.5, 0.8], [-1.0, 0.85], [-1.5, 0.82], [-2.0, 0.72], [-2.5, 0.55], [-3.0, 0.3], [-3.5, 0.02], [-3.75, -0.2]],
  lower=[[-3.75, -0.2], [-3.4, -0.3], [-3.0, -0.38], [-2.5, -0.5], [-2.0, -0.58], [-1.5, -0.62], [-1.0, -0.62], [-0.5, -0.58], [0, -0.52], [0.5, -0.48], [1.0, -0.38], [1.35, -0.25], [1.5, -0.12]],
  top=[[-3.75, -0.2], [-3.4, 0.3], [-3.0, 0.62], [-2.5, 0.95], [-2.0, 1.2], [-1.5, 1.35], [-1.0, 1.4], [-0.5, 1.38], [0, 1.3], [0.5, 1.15], [1.0, 0.95], [1.5, 0.72], [2.0, 0.45], [2.5, 0.2], [3.0, 0.02]],
  under=[[3.0, 0.02], [2.5, -0.05], [2.0, -0.12], [1.5, -0.12]], box=[-4.4, 4.4, -1.15, 2.4], window=[-4.9, 4.9, -1.7, 2.9]),
}
OV = json.load(open(out / "k4_override.json")) if (out / "k4_override.json").exists() else {}
def sp(p):
    return BO.spline(np.asarray(p, float), closed=False)
for k, p in P.items():
    p.update(OV.get(k, {}))
    t = d["tr"][k]; dc = dict(cx=DD[k]["cx"], cy=DD[k]["cy"], r=DD[k]["r"]); dc.update(p.get("disc", {}))
    up, lo, top, un = sp(p["upper"]), sp(p["lower"]), sp(p["top"]), sp(p["under"])
    opening = np.vstack([up, lo[1:-1]])                       # upper runs corner A -> B, lower B -> A
    lash = np.vstack([top, un[1:-1], up]) if k == "l" else np.vstack([top, un[1:-1], up])
    th = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    circ = np.c_[dc["cx"] + dc["r"] * np.cos(th), dc["cy"] + dc["r"] * np.sin(th)]
    # iris = disc clipped by the lids: walk the circle, replace the parts outside the opening by the lid line
    from matplotlib.path import Path as MP
    ins = MP(opening).contains_points(circ); oin = MP(circ).contains_points(opening)
    def runs(mask, pts):                                  # the cyclic runs of True, each as an ordered point list
        n = len(mask); st = [i for i in range(n) if mask[i] and not mask[i - 1]]
        out_ = []
        for s0 in st:
            j = s0; r_ = []
            while mask[j % n]:
                r_.append(pts[j % n]); j += 1
                if j - s0 >= n: break
            out_.append(np.array(r_))
        return out_ if st else ([pts] if mask.all() else [])
    ca, oa = runs(ins, circ), runs(oin, opening)
    segs = ca + oa; iris = segs.pop(0)
    while segs:                                           # chain the arcs end to start (nearest start point)
        e = iris[-1]; cands = [(min(np.linalg.norm(sg[0] - e), np.linalg.norm(sg[-1] - e)), i_) for i_, sg in enumerate(segs)]
        _, i_ = min(cands); sg = segs.pop(i_)
        iris = np.vstack([iris, sg if np.linalg.norm(sg[0] - e) <= np.linalg.norm(sg[-1] - e) else sg[::-1]])
    R = lambda a: np.round(a, 4).tolist()
    spec = dict(_note=f"r3k bride eye {k}: eye frame, origin = eye point; disc fit cx {dc['cx']:.3f} cy {dc['cy']:.3f} r {dc['r']:.3f} mm (support {DD[k]['support']}, arc {DD[k]['arc']})",
                camera=dict(origin=t["frame"]["eye"], right=t["frame"]["right"], up=t["frame"]["up"], normal=t["frame"]["normal"]),
                window=p["window"], ppm=100, reach=0.3, own_pixel=True, disc=dc, control=dict(upper=p["upper"], lower=p["lower"], top=p["top"], under=p["under"]),
                regions=[
                    dict(name=f"{k}_lash_out", **{"from": 1}, to=0, invert_of=f"{k}_lash", box=p["box"]),
                    dict(name=f"{k}_opening", **{"from": [0, 1]}, to=2, polygon=R(opening), cut=True, cut_band=0.4),
                    dict(name=f"{k}_white_out", **{"from": 2}, to=0, invert_of=f"{k}_opening", box=p["box"]),
                    dict(name=f"{k}_lash", **{"from": [0, 2]}, to=1, polygon=R(lash), cut=True, cut_band=0.4),
                    dict(name=f"{k}_iris", **{"from": [0, 1, 2]}, to=1, polygon=R(iris), cut=True, cut_band=0.4)])
    (out / f"k4_eye_{k}.json").write_text(json.dumps(spec, indent=0)); print(k, dc)
