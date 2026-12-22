"""ov.py LOOK.jpg OUT.jpg HW PX panel_col|spec.json|name_substr[|bgr] ... : draw retouch polygons (grid mm) on a retouch.py look picture (clay|paint pairs, 2 views per row)."""
import sys, json, cv2, numpy as np
im = cv2.imread(sys.argv[1]); hw = float(sys.argv[3]); px = int(sys.argv[4])
for a in sys.argv[5:]:
    p = a.split("|"); col = int(p[0]); row = 0
    if "/" in p[0]: row, col = map(int, p[0].split("/"))
    c = tuple(int(x) for x in p[3].split(",")) if len(p) > 3 else (0, 200, 255)
    S = json.load(open(p[1]))
    for r in S:
        if p[2] in r["name"]:
            P = np.array(r["poly"], float); q = np.c_[(P[:, 0] + hw) / (2 * hw) * px + col * px, (hw - P[:, 1]) / (2 * hw) * px + row * px].round().astype(np.int32)
            cv2.polylines(im, [q], True, c, 1)
cv2.imwrite(sys.argv[2], im)
