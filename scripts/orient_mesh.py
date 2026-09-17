#!/usr/bin/env python3
"""Make every face wind consistently, deterministically.

`repair_3mf.py` also orients windings, but it is not idempotent: on one file a
second pass took it from 5 inconsistent edges to 5,708 and collapsed the signed
volume from 314,069 to 22,655 mm^3, while on another the second pass was the
thing that fixed it (EXP-067). Its flood fill can start from either orientation
and successive runs oscillate.

This does one job with no ambiguity. Build the edge map, breadth-first across
the face adjacency graph, and flip any neighbour that traverses the shared edge
in the SAME direction as the face it came from — two correctly-wound adjacent
triangles always traverse their shared edge in OPPOSITE directions. Then check
the signed volume once and flip the whole mesh if it came out inside-out.

It touches nothing else: no faces removed, no vertices moved, no colour changed.
On a closed orientable manifold the result is exactly zero inconsistent edges,
which is what Bambu Studio requires -- it reports "reversed faces detected" for
even a handful, and the models that print cleanly measure zero.

Non-orientable or non-manifold regions cannot be satisfied and are reported
rather than silently left; those need faces removed, which is repair's job.
"""
import argparse
import sys
from collections import defaultdict, deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh3mf import read_3mf, write_colorgroup_3mf  # noqa: E402


def signed_volume(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def count_bad(f):
    seen = {}
    bad = 0
    for tri in f:
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            k = (min(a, b), max(a, b))
            d = 1 if a < b else -1
            if k in seen:
                if seen[k] == d:
                    bad += 1
            else:
                seen[k] = d
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()

    doc = read_3mf(a.src)
    m = doc.mesh
    v = np.asarray(m.vertices, float)
    f = np.asarray(m.triangles, int).copy()
    ci = m.face_color_index
    ci = np.zeros(len(f), int) if ci is None else np.asarray(ci)
    pal = [h[:7] for h in doc.colorgroup] or ["#CCCCCC"]

    print(f"  {len(v):,} vertices, {len(f):,} faces")
    print(f"  before: {count_bad(f):,} inconsistent edge(s), "
          f"signed volume {signed_volume(v, f):,.0f} mm^3")

    edge = defaultdict(list)
    for j, tri in enumerate(f):
        for x, y in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            edge[(min(x, y), max(x, y))].append(j)
    nm = sum(1 for e in edge.values() if len(e) > 2)
    if nm:
        print(f"  !! {nm:,} non-manifold edge(s) -- these cannot be oriented; "
              f"run repair_3mf.py first")

    def direction(j, key):
        tri = f[j]
        for x, y in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            if (min(x, y), max(x, y)) == key:
                return 1 if x < y else -1
        return 0

    visited = np.zeros(len(f), bool)
    flipped = 0
    comps = 0
    for seed in range(len(f)):
        if visited[seed]:
            continue
        comps += 1
        visited[seed] = True
        q = deque([seed])
        while q:
            j = q.popleft()
            tri = f[j]
            for x, y in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
                key = (min(x, y), max(x, y))
                dj = 1 if x < y else -1
                for k in edge[key]:
                    if k == j or visited[k]:
                        continue
                    if direction(k, key) == dj:       # same way round: wrong
                        f[k] = f[k][[0, 2, 1]]
                        flipped += 1
                    visited[k] = True
                    q.append(k)

    print(f"  flipped {flipped:,} face(s) across {comps} shell(s)")
    vol = signed_volume(v, f)
    if vol < 0:
        f = f[:, [0, 2, 1]]
        vol = -vol
        print("  whole mesh was inside-out; flipped globally")
    bad = count_bad(f)
    print(f"  after:  {bad:,} inconsistent edge(s), signed volume {vol:,.0f} mm^3")
    if bad:
        print("  !! not fully orientable -- the remainder needs faces removed")

    write_colorgroup_3mf(a.out, v, f, ci, pal)
    print(f"\n  -> {a.out}")


if __name__ == "__main__":
    main()
