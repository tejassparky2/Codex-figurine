"""p7_pv_sweep.py: piece vote on part map outputs, scored against the truth already mapped onto the same faces (diff.npz 'truth')."""
import sys, numpy as np, time
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
R = "C:/Users/tejas/Documents/figurines"; sys.path[:0] = [R + "/scripts/qa", R + "/scripts", R]
import clay_lines as CL
from qa_az.core import Part
JOBS = {"saree": ("projects/_partmap/semireal/couple_green_saree/pm.npz", "projects/_partmap/semireal/couple_green_saree/diff.npz"),
        "football": ("projects/_partmap/semireal/football_dad_son/pm.npz", "projects/_partmap/semireal/football_dad_son/diff.npz"),
        "krishna": ("projects/_partmap/semireal/krishna_flute_seated/pm.npz", "projects/_partmap/semireal/krishna_flute_seated/diff.npz"),
        "threemen": ("projects/birthday_dad_three_men/color_r1/work/pm.npz", "projects/_partmap/orders/birthday_dad_three_men_diff.npz"),
        "family": ("projects/family_four_heart/color_r1/work/pm.npz", "projects/_partmap/orders/family_four_heart_diff.npz"),
        "kick": ("projects/martial_girl_kick/color_r1/work/pm.npz", "projects/_partmap/orders/martial_girl_kick_diff.npz"),
        "beach": ("projects/beach_couple_wave/color_r1/work/pm.npz", "projects/_partmap/orders/beach_couple_wave_diff.npz")}
SET = [(g, amax, sh) for g in (-0.5, -0.9, -1.5) for amax in (60, 400) for sh in (0.5, 0.65)]
for j, (pp, dp) in JOBS.items():
    z = np.load(pp); d = np.load(dp); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64); t = d["truth"].astype(np.int64)
    assert len(t) == len(F)
    if j == "kick": L = np.where(L == 3, 1, L); t = np.where(t == 3, 1, t)
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; ok = t >= 0; tot = ar[ok].sum()
    base = ar[ok & (L != t)].sum()
    P = Part(V, F, L); kf, ke, E = CL.curvature(P, 0.12); fa, fb = E["fa"], E["fb"]; K = int(max(L.max(), t.max())) + 1
    row = [f"{j:9s} base {100*base/tot:5.2f} %"]
    for g, amax, sh in SET:
        m = ke > g; n, c = connected_components(coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(len(F),) * 2), directed=False)
        S = np.zeros((n, K)); np.add.at(S, (c, L), ar); A = S.sum(1); win = S.argmax(1); s = S.max(1) / np.maximum(A, 1e-12)
        sel = (A >= 0.5) & (A <= amax) & (s >= sh); L2 = np.where(sel[c], win[c], L)
        row.append(f"g{g} a{amax} s{sh}: {100*ar[ok & (L2 != t)].sum()/tot:5.2f}")
    print(" | ".join(row), flush=True)
