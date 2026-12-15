"""name the fragile_gate features by region (Krishna) and print one row each -> fragile_named.json"""
import json, sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r
d = json.load(open("fragile/fragile.json")); LN = {0: "skin", 1: "black", 2: "white", 3: "gold", 4: "yellow", 5: "green"}
def seg_d(p, a, b):
    a, b, p = map(np.asarray, (a, b, p)); u = b - a; t = np.clip((p - a) @ u / (u @ u), 0, 1); return float(np.linalg.norm(p - a - t * u))
fl = [([-12.9, -14.3, 29.4], [6.8, -0.3, 60.1]), ([3.3, -4.7, 50.6], [27.7, 1.9, 71.2])]
rows = []
for f in d["features"]:
    c = np.array(f["centre"]); lab = LN[f["label"]]; x, y, z = c; a, b, h = [float(v[0]) for v in r.abh(c[None])]
    if z > 106 and lab in ("green", "black", "white") and -10 < x < 20: name = "peacock feather"
    elif lab == "gold" and min(seg_d(c, *s) for s in fl) < 4: name = "flute"
    elif lab == "gold" and 95 < z < 118: name = "crown / crown points"
    elif lab == "gold" and 70 < z < 95 and abs(a) > 10: name = "earring"
    elif lab == "skin" and ((-38 < x < -11 and 57 < z < 83) or (-13 < x < 30 and 30 < z < 60)): name = "fingers / hand"
    elif lab == "skin" and z < 20: name = "foot / toes"
    elif lab == "black" and z > 60: name = "hair lock" if h < 0 or abs(a) > 14 else "beard / moustache"
    elif lab in ("gold", "green") and 25 < z < 72: name = "necklace / armlet / bangle"
    elif lab in ("yellow", "green") and z < 40: name = "dhoti hem / stole edge"
    else: name = "other"
    rows.append({"id": f["id"], "name": name, "label": lab, "centre": [round(v, 1) for v in f["centre"]], "centre_line_mm": f["centre_line_mm"],
                 "joined_pct": f["joined_pct"], "free_span_mm": f["free_span_mm"], "section_min_mm2": f.get("section_min_mm2"),
                 "section_median_mm2": f.get("section_median_mm2"), "lever_N": f.get("lever_N", f.get("lever")), "touches": f.get("touches", 0),
                 "touches_free": f.get("touches_free", 0), "trapped": f.get("touches_trapped", 0), "fail": f["fail"]})
json.dump(rows, open("fragile_named.json", "w"), indent=1)
for k in sorted(set(r_["name"] for r_ in rows)):
    g = [r_ for r_ in rows if r_["name"] == k]
    print(f"== {k}: {len(g)} features, failing {sum(bool(r_['fail']) for r_ in g)}")
    for r_ in g:
        print(f"   #{r_['id']:>2} {r_['label']:6} at {r_['centre']}: line {r_['centre_line_mm']} mm, joined {r_['joined_pct']} %, free span {r_['free_span_mm']} mm, "
              f"section min/med {r_['section_min_mm2']}/{r_['section_median_mm2']} mm2, touches {r_['touches']} (free {r_['touches_free']}, trapped {r_['trapped']})"
              + (f"  FAIL: {'; '.join(r_['fail'])}" if r_['fail'] else ""))
print(list(d["features"][0].keys()))
