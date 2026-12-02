"""CONTINUOUS collision check of every assembly move (sim_assembly.py samples positions; a thin finger could slip
between two samples).  For a straight move of B by distance T along +d into A:  every vertex of B casts a ray along +d
against A, and every vertex of A casts a ray along -d against B (both at the final pose, rays reaching back T).  Any hit
closer than the travel means that point passes through the other piece on the way in.  Then the pocket play: how far
each standing group can shift / turn inside its 0.5 mm shoe pockets.
usage: python sim_sweep.py [--json out.json]
"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parents[1]
JOB = H.parent
ROOT = JOB.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects" / "family_portrait_compare" / "new_frames"))
import mesh3mf  # noqa: E402
import raycam  # noqa: E402

NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
P = {}
for n in NAMES:
    f = JOB / "models" / "parts" / f"Family70-{n.capitalize()}-U1.3mf"
    pl = json.load(open(str(f) + ".placement.json"))
    tm = mesh3mf.read_3mf(f)
    P[n] = (np.vstack([np.asarray(m.vertices, float) for m in tm.meshes]) - np.array(pl["offset"]),
            np.vstack([np.asarray(m.triangles, np.int64) for m in tm.meshes]))


def group(names, shift=(0, 0, 0)):
    Vs, Fs, k = [], [], 0
    for n in names:
        Vs.append(P[n][0] + np.asarray(shift, float)); Fs.append(P[n][1] + k); k += len(P[n][0])
    return np.vstack(Vs), np.vstack(Fs)


def first_hits(Vsrc, Vt, Ft, d, T, tol=0.03):
    """rays from Vsrc - T*d along +d (i.e. the start pose) against target; returns hit distances < T - tol."""
    sc = raycam.scene_of(Vt, Ft)
    org = (Vsrc - T * d).astype(np.float32)
    res = sc.run(org, np.repeat(d[None], len(org), 0).astype(np.float32), output=1)
    hit = res["geomID"] >= 0
    t = np.where(hit, res["tfar"], np.inf)
    bad = t < T - tol
    return bad, t


def sweep(title, mov, fix, d, T):
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    VA, FA = group(fix)
    VB, FB = group(mov)
    badB, tB = first_hits(VB, VA, FA, d, T)              # B's points moving forward into A
    badA, tA = first_hits(VA, VB, FB, -d, T)             # A's points, seen from B: they come in along -d
    nb, na = int(badB.sum()), int(badA.sum())
    worst = 0.0
    if nb:
        worst = max(worst, float((T - tB[badB]).max()))
    if na:
        worst = max(worst, float((T - tA[badA]).max()))
    print(f"{title}: {T:g} mm travel along {d.round(2)}; points that would hit on the way in: "
          f"{nb} of {len(VB)} (moving) + {na} of {len(VA)} (fixed); deepest {worst:.2f} mm", flush=True)
    return dict(move=title, travel_mm=T, direction=d.round(3).tolist(), moving_points_hit=nb, fixed_points_hit=na,
                deepest_mm=round(worst, 3))


R = {"sweeps": [], "pocket_play": {}}
R["sweeps"].append(sweep("girl into dad", ["girl"], ["dad"], (0.50, 0.86, -0.10), 30))
R["sweeps"].append(sweep("dad + girl into grandma", ["dad", "girl"], ["grandma"], (-0.84, 0.38, 0.40), 30))
R["sweeps"].append(sweep("boy into mom", ["boy"], ["mom"], (0.81, 0.51, -0.29), 30))
B = np.load(JOB / "base" / "out" / "assembled.npz")
off = B["fig_off"].astype(float)
for title, g in [("grandpa into the base", ["grandpa"]), ("grandma + dad + girl into the base", ["grandma", "dad", "girl"]),
                 ("mom + boy into the base", ["mom", "boy"])]:
    # the group comes straight down: its points move along -z into the base; done in base coordinates
    VB, FB = group(g, off)
    VA, FA = B["bv"].astype(float), B["bf"].astype(np.int64)
    d = np.array([0, 0, -1.0]); T = 20.0
    badB, tB = first_hits(VB, VA, FA, d, T)
    badA, tA = first_hits(VA, VB, FB, -d, T)
    nb, na = int(badB.sum()), int(badA.sum())
    worst = max([0.0] + ([float((T - tB[badB]).max())] if nb else []) + ([float((T - tA[badA]).max())] if na else []))
    print(f"{title}: 20 mm straight down; points that would hit on the way in: {nb} (figure) + {na} (base); "
          f"deepest {worst:.2f} mm", flush=True)
    R["sweeps"].append(dict(move=title, travel_mm=T, direction=[0, 0, -1], moving_points_hit=nb, fixed_points_hit=na,
                            deepest_mm=round(worst, 3)))
    # pocket play: feet outline below 0.8 mm (pocket depth); a 0.5 mm clearance lets the group slide 0.5 mm and turn
    # by about 0.5 / (farthest foot point from the feet centre)
    Vm, _ = group(g)
    ft = Vm[Vm[:, 2] < 0.8][:, :2]
    c = ft.mean(0)
    rmax = float(np.linalg.norm(ft - c, axis=1).max())
    turn = float(np.degrees(0.5 / rmax))
    top = float(Vm[:, 2].max())
    R["pocket_play"][title.replace(" into the base", "")] = dict(shift_mm=0.5, turn_deg=round(turn, 2),
                                                                 head_moves_mm=round(np.radians(turn) * rmax + 0.5, 2),
                                                                 feet_reach_mm=round(rmax, 1), height_mm=round(top, 1))
    print(f"   pocket play: slide <= 0.5 mm, turn <= {turn:.2f} deg (feet reach {rmax:.0f} mm from their centre)")
if "--json" in sys.argv:
    json.dump(R, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
