#!/usr/bin/env python3
"""Delete every colour island below an area, whatever colour it is.

`optimize_toolchanges.py --despeckle` only removes an island that is surrounded
by ONE colour, because its job is to cut toolchanges per layer and an island in
a three-way corner does not reliably cost one. That leaves the fringe. Measured
on a painted bust: the white slot held 456.7 mm^2 across 115 pieces -- two of
butter, two of eye, and 105 specks totalling 8.29 mm^2 scattered through the
sclera and the forehead, which is exactly what makes an eye look dirty.

This is the blunt version and it is what a face needs: find every connected
single-colour region, and if it is smaller than --min-area give it back to its
neighbours by majority vote over shared edges, iterated until it is absorbed.
Nothing moves geometrically.

Choose --min-area against the smallest feature worth keeping, not against the
noise. On a 100 mm figure the forehead tilak is about 2 mm^2 and the eye whites
about 40 mm^2, so 1.5 mm^2 clears the fringe and keeps both. Set it too high and
the tilak goes with the dirt -- the report prints what it removed so you can see
whether it took something real.
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh3mf import read_3mf, write_colorgroup_3mf  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--min-area", type=float, default=1.5,
                    help="islands smaller than this (mm^2) are absorbed "
                         "(default 1.5)")
    ap.add_argument("--protect", action="append", default=[],
                    help="never absorb islands of this colour")
    a = ap.parse_args()

    doc = read_3mf(a.src)
    m = doc.mesh
    v = np.asarray(m.vertices, float)
    f = np.asarray(m.triangles, int)
    ci = np.asarray(m.face_color_index).copy()
    pal = [h[:7].upper() for h in doc.colorgroup]
    prot = {p.strip().upper() for p in a.protect}

    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)

    eg = defaultdict(list)
    for x, y in ((0, 1), (1, 2), (2, 0)):
        k = np.sort(f[:, [x, y]], axis=1)
        for j, (p, q) in enumerate(k):
            eg[(p, q)].append(j)
    nb = [[] for _ in range(len(f))]
    for val in eg.values():
        if len(val) == 2:
            nb[val[0]].append(val[1])
            nb[val[1]].append(val[0])

    seen = np.zeros(len(f), bool)
    comps = []
    for s in range(len(f)):
        if seen[s]:
            continue
        st, cur = [s], []
        seen[s] = True
        while st:
            u = st.pop()
            cur.append(u)
            for w in nb[u]:
                if not seen[w] and ci[w] == ci[u]:
                    seen[w] = True
                    st.append(w)
        comps.append(cur)

    doomed, kept_small = [], 0
    per_colour = defaultdict(lambda: [0, 0.0])
    for c in comps:
        ar = area[c].sum()
        if ar >= a.min_area:
            continue
        if pal[ci[c[0]]] in prot:
            kept_small += 1
            continue
        doomed.extend(c)
        per_colour[pal[ci[c[0]]]][0] += 1
        per_colour[pal[ci[c[0]]]][1] += ar

    print(f"  {len(comps):,} colour islands, {len(doomed):,} face(s) in islands "
          f"under {a.min_area} mm^2")
    for h, (n, ar) in sorted(per_colour.items(), key=lambda t: -t[1][1]):
        print(f"     {h}  {n:5d} island(s)  {ar:8.2f} mm^2")
    if kept_small:
        print(f"     {kept_small} small island(s) kept by --protect")
    if not doomed:
        print("  nothing to do")
        write_colorgroup_3mf(a.out, v, f, ci, pal)
        return

    todo = set(doomed)
    rounds = 0
    while todo:
        rounds += 1
        step = []
        for i in list(todo):
            votes = defaultdict(float)
            for j in nb[i]:
                if j not in todo:
                    votes[ci[j]] += area[j]
            if votes:
                step.append((i, max(votes, key=votes.get)))
        if not step:
            break
        for i, cnew in step:
            ci[i] = cnew
            todo.discard(i)
    print(f"  absorbed over {rounds} round(s)"
          + (f", {len(todo)} face(s) had no settled neighbour" if todo else ""))

    write_colorgroup_3mf(a.out, v, f, ci, pal)
    print(f"\n  -> {a.out}")


if __name__ == "__main__":
    main()
