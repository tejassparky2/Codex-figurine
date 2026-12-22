"""g_edges.py : pick the bare_edge findings that may be repaired by the tool (never eyes, never the scarf's designed stripes) and print their numbers.  g_edges.py bare.json lady|dog"""
import json, sys
L = json.load(open(sys.argv[1]))["list"]; who = sys.argv[2]; keep = []
EYE = {"lady": [(-48, -22, -48, -30, 114.5, 127)], "dog": [(28, 62, -56, -36, 89.5, 99)]}[who]     # x0,x1,y0,y1,z0,z1
for i, r in enumerate(L):
    x, y, z = r["at"]; p = {r["strip_of"], r["belongs_to"]}
    if 2 in p or p <= {3, 4, 5}: continue                       # whites = eyes, teeth, letters; scarf stripes are designed cuts
    if any(a <= x <= b and c <= y <= d and e <= z <= f for a, b, c, d, e, f in EYE) and not (who == "dog" and y < -50.5): continue      # y < -50.5 = the nose
    keep.append(i)
print(",".join(map(str, keep)))
