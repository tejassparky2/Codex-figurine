"""Ground truth for the gate test: what the live worker changed between r3 and 4c on each head (nearest-centroid map
of r3 faces -> 4c faces), and how much of that change the toolkit flagged on r3 (recall) / how much of its r3 flags
sit on paint that 4c kept (false alarms if 4c is right).  usage: compare.py TAG_R3 TAG_4C [render]"""
import sys, json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
ta, tb = sys.argv[1], sys.argv[2]
res = {}
for who in ("groom", "bride"):
    a = np.load(OUT / f"masks_{ta}_{who}.npz"); b = np.load(OUT / f"masks_{tb}_{who}.npz")
    va, fa_, la = a["v"].astype(float), a["f"], a["l"]
    vb, fb, lb = b["v"].astype(float), b["f"], b["l"]
    ca, cb = va[fa_].mean(1), vb[fb].mean(1)
    d, j = cKDTree(cb).query(ca)
    lb_on_a = lb[j]
    area = 0.5 * np.linalg.norm(np.cross(va[fa_[:, 1]] - va[fa_[:, 0]], va[fa_[:, 2]] - va[fa_[:, 0]]), axis=1)
    ch = (la != lb_on_a) & (d < 0.2)
    kinds = {}
    for x, y in zip(*np.unique(np.stack([la[ch], lb_on_a[ch]]), axis=1)):
        m = ch & (la == x) & (lb_on_a == y)
        kinds[f"{x}->{y}"] = round(float(area[m].sum()), 3)
    flag = a["unpainted"] | a["white_off"] | (a["lower_lid_rim"] & (la == 2))
    r = {"changed_mm2": round(float(area[ch].sum()), 3), "change_kinds_mm2": kinds,
         "flagged_r3_mm2": round(float(area[flag].sum()), 3),
         "changed_and_flagged_mm2": round(float(area[ch & flag].sum()), 3),
         "recall_of_changes": round(float(area[ch & flag].sum() / max(area[ch].sum(), 1e-9)), 3),
         "flag_on_unchanged_mm2": round(float(area[flag & ~ch].sum()), 3)}
    for k in ("brow_ridge", "upper_lid", "eyeball", "hair_strand", "hair_mass", "lower_lid_rim"):
        r[f"changed_inside_{k}_mm2"] = round(float(area[ch & a[k]].sum()), 3)
    res[who] = r
    print(who, json.dumps(r), flush=True)
    np.save(OUT / f"changed_{ta}_{tb}_{who}.npy", ch)
    if "render" in sys.argv:
        sys.path.insert(0, str(ROOT / "projects/couple_green_saree/color_v8"))
        import rv
        H = json.load(open(ROOT / "projects/couple_green_saree/color_v8/work/heads.json"))[who]
        U = np.asarray(H["up"]); yaw = H["yaw_deg"]
        mid = 0.5 * (np.asarray(H["eye_l"]["iris"]) + np.asarray(H["eye_r"]["iris"]))
        L1 = np.full(len(fa_), rv.GREY, np.int16); L1[ch] = 8; L1[flag] = 7; L1[ch & flag] = 9
        look = rv.Look(va, fa_, L1)
        tiles = []
        for cen, half, views in ((mid + U * 1.5, 7.5, ((0, 0), (0, 25), (35, 0), (-35, 0))),
                                 (mid + U * 6.0, 14.0, ((0, 0), (0, 35), (50, 15), (-50, 15)))):
            for dy, el in views:
                im, _ = look.shot(cen, half, yaw + dy, el, 420, mode="lit")
                tiles.append(rv.label(im, f"{who} r3->4c changed MAG, flagged BLUE, both CYAN y{dy:+d} e{el}"))
        rv.grid(tiles, 4).save(OUT / f"view_changes_{ta}_{who}.jpg", quality=88)
json.dump(res, open(OUT / f"compare_{ta}_{tb}.json", "w"), indent=1)
