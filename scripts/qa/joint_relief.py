"""joint_relief.py A.npz B.npz OUT_B.npz --dir el,az [--clear .2] [--up .35] : make B slide into A (run joint_path.py first, it gives the way out = --dir).
Exact boolean: B minus A moved back along the way in (takes off every hook) and minus A shifted by --clear to 5 sides (room for glue and print error).  Colours and caps are carried over by face id; new faces = glue face (cap) in the nearest colour of B.
Prints what went off on the visible side.  Tried first and refused: pushing vertices along their normal (thin seam lips have normals that point the wrong way; it ran away to 60 mm)."""
import argparse, sys, time, numpy as np, manifold3d as m3
from pathlib import Path
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent)); sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
from joint_path import vec


def mk(v, f, i): return m3.Manifold(m3.Mesh(run_index=np.array([0, 3 * len(f)], "u4"), run_original_id=np.array([i], "u4"), vert_properties=np.ascontiguousarray(v.astype("f4")), tri_verts=np.ascontiguousarray(f.astype("u4")), face_id=np.arange(len(f), dtype="u4")))


def back(M, i, z, n):      # labels back by face id
    o = M.to_mesh(); r = np.asarray(o.run_index) // 3; f = np.asarray(o.tri_verts).astype("i8"); v = np.asarray(o.vert_properties)[:, :3]; fid = np.asarray(o.face_id).astype("i8"); src = np.full(len(f), -1, "i8")
    for a, c, q in zip(r[:-1], r[1:], np.asarray(o.run_original_id)):
        if q == i: src[a:c] = fid[a:c]
    out = {k: z[k][np.maximum(src, 0)] for k in z if k not in "vf" and len(z[k]) == n}; return dict(v=v, f=f, **out), src


def unpinch(v, f, step=.001, rounds=6):
    """The boolean leaves points where two sheets touch exactly; the slicer welds them (0.1 um) -> non-manifold edges and
    weld_safe.py withholds the part (family of 4, 2026-12-18: dad 3403, girl 352).  Push every extra point of such a group
    1-3 um into its own solid until the weld is clean (both frames weld_safe audits).  Returns v, report."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import weld_safe as W, export_paint as E
    v = v.astype(np.float64).copy(); f = f.astype(np.int64); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); vn = np.zeros_like(v)
    for i in range(3): np.add.at(vn, f[:, i], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12); a = W._audit(v, f, E.DEFAULT_BED); r = [a]
    for it in range(rounds):
        if all(a[k]["nonmanifold"] == 0 for k in ("model", "plate")): break
        for P in W._frames(v, E.DEFAULT_BED):
            _, ids, cnt = np.unique(np.round(P, 4), axis=0, return_inverse=True, return_counts=True); ids = ids.ravel(); seen = set()
            for j in np.flatnonzero(cnt[ids] > 1):
                if ids[j] in seen: v[j] -= vn[j] * step * (1 + it)
                else: seen.add(ids[j])
        a = W._audit(v, f, E.DEFAULT_BED); r.append(a)
    return v, r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("out"); ap.add_argument("--dir", required=True); ap.add_argument("--clear", type=float, default=.2); ap.add_argument("--up", type=float, default=.35, help="extra gap under glue faces that look down: they print on supports and keep rough bits"); ap.add_argument("--steps", default=".1,.2,.3,.45,.6,.8,1,1.25,1.6,2,2.5,3.2,4,5,6.5"); ap.add_argument("--play", type=float, default=.12, help="room to every side while sliding in (printed parts are never exact); check with joint_exact.py"); a = ap.parse_args(); t = time.time(); A = np.load(a.a); Z = {k: np.load(a.b)[k] for k in np.load(a.b).files}; d = vec(*[float(q) for q in a.dir.split(",")]); u = np.cross(d, [0, 0, 1.]); u /= np.linalg.norm(u); w = np.cross(d, u); i = m3.Manifold.reserve_ids(2)
    G, B = mk(A["v"], A["f"], i), mk(Z["v"], Z["f"], i + 1); v0 = B.volume(); print(G.status(), B.status()); lo, hi = Z["v"].min(0) - 12, Z["v"].max(0) + 12; lo[2] -= 5; G = G ^ m3.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())
    sh = [d * a.clear, u * a.clear, -u * a.clear, w * a.clear, -w * a.clear] + [np.array([0, 0, a.up])] * (a.up > 0) + [-d * float(s) + o * a.play for s in a.steps.split(",") for o in (0 * u, u, -u, w, -w)]
    tools, seen = [], 0.        # one cut for all steps: find where each step still bites, take only that small block of A, join the blocks, subtract once (minutes -> seconds)
    for s in sh:
        T = G.translate(np.array(s).tolist()); X = T ^ B; vol = X.volume()
        if vol < 1e-3: continue
        seen = max(seen, vol); q = [np.array(x.bounding_box()) for x in X.decompose() if x.volume() > 1e-5]; q = [np.r_[k[:3] - .15, k[3:] + .15] for k in q]; n0 = 0
        while len(q) != n0:     # boxes that touch become one
            n0 = len(q); r = []
            for k in q:
                for m in range(len(r)):
                    if (k[:3] <= r[m][3:]).all() and (r[m][:3] <= k[3:]).all(): r[m] = np.r_[np.minimum(r[m][:3], k[:3]), np.maximum(r[m][3:], k[3:])]; break
                else: r.append(k)
            q = r
        tools += [T ^ m3.Manifold.cube((k[3:] - k[:3]).tolist()).translate(k[:3].tolist()) for k in q]
    print("blocks to cut", len(tools), "largest overlap %.3f mm3" % seen, round(time.time() - t, 1), "s", flush=True)
    if tools: U = m3.Manifold.batch_boolean(tools, m3.OpType.Add); print("tool", U.num_tri(), "triangles", round(time.time() - t, 1), "s", flush=True); B = B - U
    p = sorted(B.decompose(), key=lambda m: -m.volume()); print("off %.2f mm3, loose crumbs %d (%.3f mm3)" % (v0 - p[0].volume(), len(p) - 1, sum(q.volume() for q in p[1:])), round(time.time() - t, 1), "s"); z, src = back(p[0], i + 1, Z, len(Z["f"])); new = src < 0; c = z["v"][z["f"]].mean(1); c0 = Z["v"][Z["f"]].mean(1); j = cKDTree(c0).query(c[new])[1]; cap0 = Z["cap"].astype(bool)
    for k in z:
        if k in "vf": continue
        z[k][new] = Z[k][j]
    z["cap"] = z["cap"].astype(bool); z["cap"][new] = True; dd = cKDTree(z["v"]).query(Z["v"])[0]; vis = np.zeros(len(Z["v"]), bool); vis[np.unique(Z["f"][~cap0])] = 1; vis &= dd > a.clear + .15
    print("new glue faces", int(new.sum()), "| visible side moved by more than %.2f mm at %d corners, up to %.2f mm" % (a.clear + .15, vis.sum(), dd[vis].max() if vis.any() else 0)); P = Z["v"][vis]; [print("   ", P[q].round(1), round(float(dd[vis][q]), 2)) for q in np.argsort(-dd[vis])[::max(1, len(P) // 10)][:10]]; v2, ur = unpinch(z["v"], z["f"]); z["v"] = v2; print("touching points pulled apart: non-manifold after weld %d -> %d" % (ur[0]["model"]["nonmanifold"], ur[-1]["model"]["nonmanifold"])); np.savez(a.out, **z)


if __name__ == "__main__": main()
