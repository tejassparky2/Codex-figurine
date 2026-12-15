"""eval_1215: summary of a face_art_check report.json -> totals per source and per (paint -> says) and per feature"""
import json, sys
from collections import defaultdict
for p in sys.argv[1:]:
    d = json.load(open(p))
    print(p, {k: v for k, v in d.items() if k != "faces"})
    for f in d["faces"]:
        print("  face", {k: v for k, v in f.items() if k not in ("art", "texture")})
        for s in ("art", "texture"):
            r = f.get(s)
            if not isinstance(r, dict):
                print("   ", s, r); continue
            by = defaultdict(float); feat = defaultdict(float)
            for g in r["regions"]:
                by[f"{g['paint']}->{g['says']}"] += g["area_mm2"]; feat[g["feature"]] += g["area_mm2"]
            print(f"    {s}: {r['disagree_mm2']} mm2, {len(r['regions'])} regions, unknown {len(r['unknown'])};",
                  {k: round(v, 1) for k, v in sorted(by.items(), key=lambda kv: -kv[1])}, {k: round(v, 1) for k, v in feat.items()})
