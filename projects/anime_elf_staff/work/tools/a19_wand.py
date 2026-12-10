"""A19 wand (owner 2026-12-11, on the blind-test wand: "This wand looks perfect to art", then "Yes" to using it).

New staff = OUR proven shaft (staff_a17z below t = T_TOP: rod r 2.0 through both fist sockets, red collar depth stop on
the upper-fist landing, key tab) + the blind-test pipeline's KEPT TRIPO SCULPT:
  top    = test staff_A (gold neck, moon, red ball, ribbons; its thin r 1.7 pole ends up inside our thicker shaft)
  bottom = test staff_B (Tripo gold ferrule)
  + one red cylinder r R_VIS (our visible shaft radius) from T_TOP-1 up into the gold neck (t 25.5).
Split like the test (ANIME_METHOD 2a): A from above (collar + key, sits on the upper landing), B from below, seam inside
the lower fist at t -34.75, pin r 0.765 x 2 on B, socket r 0.915 x 2.3 in A.  The figure (figure_a18l) is NOT changed.
Colours by face provenance (manifold3d run_original_id / face_id): ours keeps its labels (3 gold, 5 red), test 0 red /
1 gold, new cylinder / pin / socket walls red.

usage: a19_wand.py OUT.npz   (writes OUT.npz with v f l kind; kind 0 ours, 1 test A, 2 test B, 3 shaft cyl, 4 pin)
"""
import sys, json, numpy as np, trimesh
import manifold3d as m3

TEST = "C:/Users/tejas/Documents/claude 3d model color/work/anime_elf/staff/"
C0 = np.array([-12.70355488, -20.50539084, 90.17552636]); AX = np.array([-0.09700185, -0.13020093, 0.98673115])
AX = AX / np.linalg.norm(AX)
T_TOP, T_BOT, T_NECK, R_VIS = 10.0, -75.0, 25.5, 2.24
SEAM = -34.75; PIN_R, PIN_L, SOCK_R, SOCK_D = 0.765, 2.0, 0.915, 2.3
RED, GOLD = 5, 3


def to_man(V, F, oid):
    mesh = m3.Mesh(vert_properties=np.ascontiguousarray(V, np.float32), tri_verts=np.ascontiguousarray(F, np.uint32))
    M = m3.Manifold(mesh)
    st = M.status()
    if str(st) != "Error.NoError":
        raise RuntimeError(f"manifold {oid}: {st}")
    return M.as_original(), M


def trim(M, keep_above, t):
    """keep t >= t (keep_above) or t <= t."""
    d0 = float(C0 @ AX + t)
    if keep_above:
        return M.trim_by_plane(tuple(AX), d0)
    return M.trim_by_plane(tuple(-AX), -d0)


def cyl(r, t0, t1, seg=160):
    c = m3.Manifold.cylinder(t1 - t0, r, r, seg)          # along +z from 0
    z = np.array([0, 0, 1.0]); v = np.cross(z, AX); s = np.linalg.norm(v); cth = z @ AX
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    R = np.eye(3) + K + K @ K * ((1 - cth) / s ** 2)
    p = C0 + AX * t0
    T = np.c_[R, p]                                         # 3x4
    return c.transform(T.tolist()).as_original()


srcmesh = {}


def main():
    out = sys.argv[1]
    z = np.load("staff_a17z.npz"); oV, oF, oL = z["v"].astype(float), z["f"], z["l"]
    A = trimesh.load(TEST + "staff_A.ply", process=False); LA = np.load(TEST + "staff_A_labels.npy")
    B = trimesh.load(TEST + "staff_B.ply", process=False); LB = np.load(TEST + "staff_B_labels.npy")
    src = {}
    global srcmesh
    srcmesh = {"ours": trimesh.Trimesh(oV, oF, process=False), "testA": A, "testB": B}
    Mo, _ = to_man(oV, oF, "ours"); src[Mo.original_id()] = ("ours", np.where(oL == GOLD, GOLD, RED))
    Ma, _ = to_man(np.asarray(A.vertices), np.asarray(A.faces), "A"); src[Ma.original_id()] = ("testA", np.where(LA == 1, GOLD, RED))
    Mb, _ = to_man(np.asarray(B.vertices), np.asarray(B.faces), "B"); src[Mb.original_id()] = ("testB", np.where(LB == 1, GOLD, RED))
    ours = trim(trim(Mo, False, T_TOP), True, T_BOT)
    shaft = cyl(R_VIS, T_TOP - 1.0, T_NECK); src[shaft.original_id()] = ("cyl", None)
    S = ours + shaft + Ma + Mb
    print("union: volume %.1f mm3, genus %d, status %s" % (S.volume(), S.genus(), S.status()))
    # split + pin / socket
    pin = cyl(PIN_R, SEAM - 0.5, SEAM + PIN_L); src[pin.original_id()] = ("pin", None)
    sock = cyl(SOCK_R, SEAM - 0.5, SEAM + SOCK_D); src[sock.original_id()] = ("sock", None)
    PA = trim(S, True, SEAM) - sock
    PB = trim(S, False, SEAM) + pin
    res = {}
    for nm, P in (("A", PA), ("B", PB)):
        parts = P.decompose()
        vols = sorted([p.volume() for p in parts], reverse=True)
        if len(parts) > 1:
            print(f"  {nm}: {len(parts)} bodies, volumes {np.round(vols, 3)} -> keep the largest")
            P = max(parts, key=lambda p: p.volume())
        mesh = P.to_mesh()
        V = np.asarray(mesh.vert_properties)[:, :3].astype(float); F = np.asarray(mesh.tri_verts).astype(np.int64)
        rid = np.asarray(mesh.run_original_id); ri = np.asarray(mesh.run_index); fid = np.asarray(mesh.face_id)
        L = np.full(len(F), RED, np.int16); K = np.zeros(len(F), np.int16)
        for k, o in enumerate(rid):
            a0, a1 = ri[k] // 3, ri[k + 1] // 3
            name, lab = src.get(int(o), ("?", None))
            K[a0:a1] = {"ours": 0, "testA": 1, "testB": 2, "cyl": 3, "pin": 4, "sock": 4}.get(name, 9)
            if lab is not None and a1 > a0:
                sm = srcmesh[name]                        # manifold reorders triangles: face_id is not the input order
                cen = V[F[a0:a1]].mean(1)
                _, _, tri = trimesh.proximity.closest_point(sm, cen)
                L[a0:a1] = lab[tri]
        res[nm] = (V, F, L, K)
        t = (V - C0) @ AX
        print(f"  {nm}: {len(F)} faces, volume {P.volume():.1f} mm3, genus {P.genus()}, t {t.min():.2f}..{t.max():.2f}, "
              f"gold {np.mean(L == GOLD) * 100:.1f}% faces, sources {np.unique(K, return_counts=True)}")
    np.savez_compressed(out, **{f"{nm}_{k}": v for nm, (V, F, L, K) in res.items() for k, v in zip("vflk", (V, F, L, K))})
    print("wrote", out)


if __name__ == "__main__":
    main()
