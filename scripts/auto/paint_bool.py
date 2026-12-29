"""paint_bool.py : cut and join coloured meshes with manifold3d and KEEP the paint (order 61 wobble heads, 2026-12-29).
Every triangle carries its number in through `face_id`; after any +, -, ^ each new triangle is looked up again, so untouched surface keeps its exact paint and only the cut faces get a new colour.
  P = Paint(); a = P.add(v, f, l); b = P.solid(manifold, colour); v, f, l, new = P.out(a - b)        new = True on faces that came from a tool, l there = the tool's colour"""
import numpy as np, manifold3d as mf


class Paint:
    def __init__(s): s.t = {}

    def add(s, v, f, l, tool=False):
        i = mf.Manifold.reserve_ids(1); f = np.array(f, np.uint32, order='C')
        m = mf.Manifold(mf.Mesh(np.array(v, np.float32, order='C'), f, run_index=np.array([0, f.size], np.uint32), run_original_id=np.array([i], np.uint32), face_id=np.arange(len(f), dtype=np.uint32)))
        assert str(m.status()).endswith("NoError"), m.status(); s.t[i] = (np.asarray(l, np.int16), tool); return m

    def solid(s, m, colour): u = m.to_mesh(); f = np.asarray(u.tri_verts); return s.add(np.asarray(u.vert_properties)[:, :3], f, np.full(len(f), colour), True)

    def out(s, m):
        u = m.to_mesh(); v, f = np.asarray(u.vert_properties)[:, :3].astype(np.float64), np.asarray(u.tri_verts).astype(np.int64); q = np.asarray(u.face_id); l = np.zeros(len(f), np.int16); new = np.zeros(len(f), bool); r = np.asarray(u.run_index) // 3; seen = np.zeros(len(f), bool)
        for k, i in enumerate(np.asarray(u.run_original_id)):
            a, b = int(r[k]), int(r[k + 1])
            if b > a: L, tool = s.t[int(i)]; l[a:b] = L[q[a:b]]; new[a:b] = tool; seen[a:b] = True
        assert seen.all(), "faces without a source"; w = np.unique(f); n = np.full(len(v), -1); n[w] = np.arange(len(w)); return v[w], n[f], l, new


def biggest(m, keep=1):                                  # drops crumbs, says what went
    p = sorted(m.decompose(), key=lambda q: -q.volume()); print("   pieces", [round(q.volume(), 2) for q in p[:6]]); return p[0] if keep == 1 else mf.Manifold.compose(p[:keep])
