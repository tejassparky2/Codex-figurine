"""teeth_fill.py IN.npz OUT.npz --pal .. --at x,y,z --arch y0,k [--lean .3] [--teeth 0,2.1,3.8,5.2] : one even row of teeth from lip to lip (owner 2026-12-23 "Fix theeth please").
For Tripo mouths with separate crowns: pointed eye teeth, uneven lower edge, gaps down to the lower lip, open corners.  The opening is read from the front (white crowns + the cavity beside them);
crowns are cut back and the opening is filled with one smooth dental arch y = y0 + k * dx^2 (y0 = depth at the lower lip in the middle, just behind the lip edge), leaning forward to the upper lip, with
shallow grooves between the teeth.  Lips are not touched: the filling ends inside them, so its edge is the lip fold itself.  --at = middle of the mouth (x = mid line), front view (yaw 0)."""
import argparse, sys; from pathlib import Path; import numpy as np, cv2, manifold3d as M
R_ = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R_), str(R_ / "scripts"), str(R_ / "scripts" / "qa")]
import npz_store, review_crops as RC, spot_fix as SF  # noqa
from scipy import ndimage as ndi; from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc


def mesh(v, f, i): f = np.array(f, np.uint32, order="C"); return M.Manifold(M.Mesh(vert_properties=np.array(v, np.float32, order="C"), tri_verts=f, run_index=np.array([0, 3 * len(f)], np.uint32), run_original_id=np.array([i], np.uint32), face_id=np.arange(len(f), dtype=np.uint32)))


def slab(gx, gz, Y, back):
    """closed solid between the height field y = Y(z, x) and the flat back"""
    a, b = np.meshgrid(gx, gz); n, w = Y.size, len(gx); v = np.r_[np.c_[a.ravel(), Y.ravel(), b.ravel()], np.c_[a.ravel(), np.full(n, back), b.ravel()]]; i = np.arange(n).reshape(Y.shape); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); f = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; f = np.r_[f, f[:, ::-1] + n]
    rim = np.r_[i[0], i[1:, -1], i[-1, -2::-1], i[-2:0:-1, 0]]; nx = np.roll(rim, -1); return v, np.r_[f, np.c_[rim, rim + n, nx + n], np.c_[rim, nx + n, nx]]


def art_teeth(a, X, Z, at, hole, base, up, arch, mm, corner, white):
    """depth and colour of every pixel from the traced picture: the picture's lip lines are laid on the model's lip lines, every tooth is a cushion with round edges, the lower row stands behind"""
    import json; d = json.loads(Path(a.art).read_text()); w, h = d["size"]; N = len(X); x = X[0]; col = hole.any(0); xl, xr = x[col].min(), x[col].max(); m = d["mid"]; ax = np.where(x < at[0], m - (at[0] - x) / (at[0] - xl) * (m - d["corners"][0]), m + (x - at[0]) / (xr - at[0]) * (d["corners"][1] - m)); s_ = (xr - xl) / (d["corners"][1] - d["corners"][0])
    zu = Z[np.clip(up, 0, N - 1), 0]; c = np.polyfit(x[col], zu[col], 6); even = lambda q: (q + np.interp(2 * at[0] - x, x, q)) / 2; zu = even(np.polyval(c, np.clip(x, xl, xr))); zl = even(base) - a.trim; g = lambda q: np.interp(ax, *np.array(d[q], float).T); ua, la = g("upper_lip"), g("lower_lip"); hm = np.maximum(zu - zl, .35); ay = ua[None] + (zu[None] - Z) / hm[None] * np.maximum(la - ua, 40)[None]; AX = np.tile(ax, (N, 1))
    smp = lambda f, o=1: ndi.map_coordinates(f.astype(np.float32), [np.clip(ay, 0, h - 1), np.clip(AX, 0, w - 1)], order=o); top = np.full((h, w), -9e9); any_ = np.zeros((h, w), bool)
    for t in d["teeth"]:
        q = np.array(t, float)
        for _ in range(3): q = np.stack([.75 * q + .25 * np.roll(q, -1, 0), .25 * q + .75 * np.roll(q, -1, 0)], 1).reshape(-1, 2)
        k = np.zeros((h, w), np.uint8); cv2.fillPoly(k, [np.round(q * 16).astype(np.int32)], 1, shift=4); any_ |= k > 0; top = np.maximum(top, np.where(k > 0, ndi.distance_transform_edt(k), -ndi.distance_transform_edt(1 - k)))
    e = smp(top) * s_; tooth = e > 0; cush = .26 * np.clip(1 - e / .42, 0, 1) ** 2; dx = np.abs(X - at[0]); step = a.step * np.clip(1.15 - dx / 14, .5, 1); lo_x = np.array(d["lower_cuts"], float); near = np.abs(AX[..., None] - lo_x).min(-1) * s_; ends = [min(min(q[0] for q in t) for t in d["teeth"]), max(max(q[0] for q in t) for t in d["teeth"])]
    front = arch - a.lean * (Z - base[None]); Y = np.where(tooth, front - step + cush, front + .16 * np.clip(1 - near / .2, 0, 1)); out = (~tooth) & ((AX < ends[0] + 40) | (AX > ends[1] - 40)); Y = np.where(out, front + 1.3, Y); Y = ndi.gaussian_filter(Y, .055 / mm); print(f"art teeth: {len(d['teeth'])} upper teeth, middle ones {(d['teeth'][0][4][0] - d['teeth'][0][11][0]) * s_:.2f} mm wide, opening {hm[N // 2]:.2f} mm high, corners {out[hole].sum() * mm * mm:.1f} mm2")
    return Y, np.where(ndi.distance_transform_edt(out) * mm > .16, corner, white)      # the side wall of the last tooth stays white, one clean line


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--pal", required=True); ap.add_argument("--at", required=True); ap.add_argument("--arch", required=True); ap.add_argument("--half", type=float, default=9.)
    ap.add_argument("--teeth", default="0,2.1,3.8,5.2"); ap.add_argument("--groove", type=float, default=.14); ap.add_argument("--power", type=float, default=3., help="roundness of a tooth: 2 = round, 6 = flat with narrow grooves"); ap.add_argument("--art", help="teeth traced from the approved picture (json: lip lines, one outline per tooth): the same teeth in the same places"); ap.add_argument("--corner", default="skin"); ap.add_argument("--step", type=float, default=.42, help="mm the upper teeth stand in front of the lower ones"); ap.add_argument("--trim", type=float, default=.12, help="mm the lower lip edge is evened out below its smooth line"); ap.add_argument("--lean", type=float, default=.3); ap.add_argument("--back", type=float, default=None); a = ap.parse_args(); z = np.load(a.inp); names, hx = RC.hexes(a.pal); W_, S_ = names.index("white"), names.index("skin"); L = z["l"].astype(int); at = np.array([float(t) for t in a.at.split(",")]); y0, k = map(float, a.arch.split(","))
    C = RC.Crops(z["v"], z["f"], L, hx, -1); _, i, p = SF.panel(C, at, a.half, 0., 0., hx); N = SF.PX; mm = 2 * a.half / N; D = np.where(i >= 0, p[..., 1], y0 + 9); lab = np.where(i >= 0, L[np.maximum(i, 0)], -1); g = (np.arange(N) + .5) * mm - a.half; X = np.tile(at[0] + g, (N, 1)); Z = at[2] - np.tile(g[:, None], (1, N)); dx = X - at[0]; arch = y0 + k * dx**2
    big1 = lambda m: (lambda n_g: n_g[1] == np.bincount(n_g[1][m > 0]).argmax())(cv2.connectedComponents(m.astype(np.uint8))); soft = lambda m: ndi.gaussian_filter(m.astype(float), .10 / mm) > .5; near = (np.abs(Z - at[2]) < 2.4)
    O = ndi.gaussian_filter(ndi.binary_dilation(big1(cv2.morphologyEx(((lab == W_) & near).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))), iterations=2).astype(float), .04 / mm) > .5      # the old crowns, whole: cut back to the arch
    hole = O | ((lab == S_) & (D > arch + .9) & (np.abs(dx) > 3.) & near); hole = soft(big1(cv2.morphologyEx(hole.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))))      # + the open corners
    col = hole.any(0); low = Z[N - 1 - hole[::-1].argmax(0), 0]; print(f"opening {hole.sum() * mm * mm:.1f} mm2, x {X[0][col].min():.1f} .. {X[0][col].max():.1f}"); c_ = np.polyfit(dx[0][col], low[col], 4); base = np.polyval(c_, np.clip(dx[0], dx[0][col].min(), dx[0][col].max()))
    up = np.where(col, hole.argmax(0), N); mid_ = (np.arange(N)[:, None] >= up[None] + 3) & (Z > base[None] - a.trim * np.clip(np.minimum(dx - dx[0][col].min() - .3, dx[0][col].max() - .3 - dx) / 2.2, 0, 1)) & (dx > dx[0][col].min() + .3) & (dx < dx[0][col].max() - .3); O = O | mid_      # one smooth lower edge: no dents where the pointed tips sat in the lip
    e = np.unique([t_ * float(t) for t in a.teeth.split(",") for t_ in (-1, 1)]); e = np.r_[-99, e, 99]; j = np.clip(np.searchsorted(e, dx[0]) - 1, 0, len(e) - 2); u_ = np.zeros(N); f_ = (j > 0) & (j < len(e) - 2); u_[f_] = (2 * dx[0][f_] - e[j[f_]] - e[j[f_] + 1]) / (e[j[f_] + 1] - e[j[f_]]); r_ = np.minimum(np.abs(dx[0] - e[1]), np.abs(dx[0] - e[-2])); u_[~f_] = np.clip(1 - r_[~f_] / 1.3, 0, 1)
    Y = arch - a.lean * (Z - base[None]) + a.groove * np.abs(u_[None]) ** a.power; Y = np.minimum(Y, (a.back or y0 + 6.5) - .3)                      # leans forward going up: hangs over nothing, meets the lower lip in its fold
    paint = np.full((N, N), W_)
    if a.art: Y, paint = art_teeth(a, X, Z, at, hole, base, up, arch, mm, names.index(a.corner), W_); Y = np.minimum(Y, (a.back or y0 + 6.5) - .3)
    s = 1 if a.art else 2; A = slab(X[0, ::s], Z[::-s, 0], Y[::-s, ::s], a.back or y0 + 6.5); ids = [int(t) for t in np.arange(3) + M.Manifold.reserve_ids(3)]
    def prism(mask, i_):
        c, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); q = max(c, key=cv2.contourArea)[:, 0].astype(float); q = np.stack([ndi.gaussian_filter1d(q[:, j], 2.5, mode="wrap") for j in (0, 1)], 1)[::3]; q = np.c_[at[0] + (q[:, 0] + .5) * mm - a.half, at[2] + a.half - (q[:, 1] + .5) * mm]
        e = M.Manifold.extrude(M.CrossSection([q], M.FillRule.NonZero), 14).to_mesh(); v = np.asarray(e.vert_properties)[:, :3]; f = np.asarray(e.tri_verts); v = np.c_[v[:, 0], v[:, 2] + y0 - 5, v[:, 1]]; return mesh(v, f[:, ::-1], i_)
    man = mesh(z["v"], z["f"], ids[0]); arc = mesh(*A, ids[1]); print("solids", man.status(), arc.status(), "volume", round(arc.volume(), 1)); arc = arc if arc.volume() > 0 else mesh(A[0], A[1][:, ::-1], ids[1]); wide = ndi.distance_transform_edt(~hole) * mm < .7
    front = prism(O, ids[2]) - arc; out = (man - front) + (arc ^ prism(wide, ids[2])); g = out.to_mesh(); V = np.asarray(g.vert_properties)[:, :3]; F = np.asarray(g.tri_verts).astype(np.int64); fid = np.asarray(g.face_id).astype(np.int64); src = np.repeat(np.asarray(g.run_original_id), np.diff(np.asarray(g.run_index)) // 3)
    new = np.full(len(F), W_); m = src == ids[0]; new[m] = L[fid[m]]; new[src == ids[2]] = S_; cf = V[F[src == ids[1]]].mean(1); new[src == ids[1]] = paint[np.clip(((at[2] + a.half - cf[:, 2]) / mm).astype(int), 0, N - 1), np.clip(((cf[:, 0] - at[0] + a.half) / mm).astype(int), 0, N - 1)]; cc_ = V[F].mean(1); new[m & (new == W_) & (np.abs(cc_ - at) < [a.half, 7, 2.6]).all(1)] = S_; pr = np.ones(len(F), bool); pr[m] = z["protect"].astype(bool)[fid[m]] if "protect" in z else False; E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); q = E[:, 0] * len(V) + E[:, 1]; o = np.argsort(q, kind="stable"); t = q[o][1:] == q[o][:-1]; r = np.tile(np.arange(len(F)), 3)[o]
    n, c = cc(sparse.coo_matrix((np.ones(t.sum()), (r[:-1][t], r[1:][t])), shape=(len(F),) * 2), directed=False); big = np.bincount(c).argmax(); keep = c == big; print("bodies", n, "faces dropped (closed pockets)", (~keep).sum(), "| new faces", (~m & keep).sum()); F, new, pr = F[keep], new[keep], pr[keep]
    u, inv = np.unique(F, return_inverse=True); np.savez(a.out, v=V[u].astype(np.float32), f=inv.reshape(-1, 3).astype(np.int32), l=new.astype(np.int16), protect=pr); print(a.out, len(F))


if __name__ == "__main__": main()
