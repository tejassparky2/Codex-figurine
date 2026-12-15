"""Sort autocheck printable findings (>= 0.16 mm2) by region, with the reason each class is not a leak / not fixed.
usage: strand_classes.py groom|bride AUTOCHECK.json OUT.json"""
import sys, json
import numpy as np

EYES = {"groom": [(-23.077, -8.406, 100.552), (-9.524, -11.478, 99.644)],
        "bride": [(9.0, -10.8, 91.2), (12.6, -22.0, 90.0)]}


def cls(who, f):
    p = np.array(f["at"]); x, y, z = p
    if min(np.linalg.norm(p - np.array(e)) for e in EYES[who]) < 4.0:
        return "eye box (protected; sculpted lash spikes / designed iris+lash)"
    if who == "groom":
        if -16 < x < -6 and 86.5 < z < 90.0 and y < -9:
            return "mouth: upper-lip skin band, teeth edge, moustache tips (sculpted, clay edges)"
        if z < 90.0:
            return "beard / chin: sculpted beard spikes (clay edges)"
        if x < -26 or y > 0:
            return "sideburn / hair over the ear: sculpted strand grooves (clay edges)"
        return "glasses rim / brow (frame = designed black, deepened)"
    if z < 0.6:
        return "base rim: first 0.6 mm of the cut bottom (plate side, 1-3 layers)"
    if 9 < x < 15 and -20 < y < -9 and 78.5 < z < 81:
        return "mouth: teeth / lip (designed, thin by design)"
    if z > 88:
        return "hairline / brow: sculpted strands (clay edges)"
    if 28 < x < 36 and -26 < y < -20 and 73 < z < 83:
        return "jhumka (stud rim smoothed in r3b; jhumka bead gaps are clay)"
    return "saree / blouse folds and borders: thin real fold bands (kept by the owner rule)"


who, src, out = sys.argv[1:4]
x = json.load(open(src))["rounds"][0]
pr = [f for f in x if f.get("area_mm2", 0) >= 0.16]
tab = {}
for f in pr:
    c = cls(who, f); t = tab.setdefault(c, dict(n=0, mm2=0.0, kinds={}, items=[]))
    t["n"] += 1; t["mm2"] = round(t["mm2"] + f["area_mm2"], 3); t["kinds"][f["kind"]] = t["kinds"].get(f["kind"], 0) + 1
    t["items"].append([f["kind"], round(f["area_mm2"], 3), f["at"]])
json.dump(dict(total=len(pr), classes=tab), open(out, "w"), indent=1)
print(who, "printable", len(pr))
for c, t in sorted(tab.items(), key=lambda kv: -kv[1]["mm2"]):
    print(f"  {t['n']:3d}  {t['mm2']:6.2f} mm2  {t['kinds']}  {c}")
