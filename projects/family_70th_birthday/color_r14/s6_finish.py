"""Stage 6: glasses frames re-cut on their own geometry, the girl's hair strands that the person map gives to grandma,
stray specks.  usage: python s6_finish.py in.npz out.npz"""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import geo, snap
from s4_hair import relabel, HAIR

FRAME = {0: geo.BLACK, 1: geo.BLACK, 5: geo.LBLUE}


def despeck(V, F, L, per, protect, max_mm2, labels=None, log=print):
    """components (same label, same person) smaller than max_mm2 take the label they share the longest border with."""
    N, A = geo.normals(V, F); fa, fb = geo.adjacency(F)
    same = (L[fa] == L[fb]) & (per[fa] == per[fb])
    g = coo_matrix((np.ones(same.sum(), bool), (fa[same], fb[same])), shape=(len(F), len(F)))
    n, comp = connected_components(g, directed=False)
    area = np.bincount(comp, weights=A, minlength=n)
    pcount = np.bincount(comp, weights=protect, minlength=n)
    small = (area < max_mm2) & (pcount == 0)
    if labels is not None:
        lab_of = np.zeros(n, np.int16); lab_of[comp] = L; small &= np.isin(lab_of, labels)
    cross = ~same & (small[comp[fa]] | small[comp[fb]])
    el = np.linalg.norm(V[F[fa[cross]]].mean(1) - V[F[fb[cross]]].mean(1), axis=1) + 1e-6
    out = L.copy(); votes = {}
    ca, cb, la, lb = comp[fa[cross]], comp[fb[cross]], L[fa[cross]], L[fb[cross]]
    M = np.zeros((n if n < 1 else 1,))  # placeholder
    key_c = np.concatenate([ca[small[ca]], cb[small[cb]]]); key_l = np.concatenate([lb[small[ca]], la[small[cb]]])
    w = np.concatenate([el[small[ca]], el[small[cb]]])
    ok = True
    uc, inv = np.unique(key_c, return_inverse=True)
    tab = np.zeros((len(uc), 10)); np.add.at(tab, (inv, key_l), w)
    own = np.zeros(n, np.int16); own[comp] = L
    tab[np.arange(len(uc)), own[uc]] = 0
    best = tab.argmax(1); has = tab.max(1) > 0
    newlab = np.full(n, -1, np.int16); newlab[uc[has]] = best[has]
    ch = newlab[comp] >= 0
    out[ch] = newlab[comp][ch]
    log(f"  despeck < {max_mm2} mm2: {int(has.sum())} specks, {A[ch].sum():.1f} mm2")
    return out


if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    prot, keep, frm0 = z["prot"], z["frm"], z["frm0"]; per = geo.person_of(par)
    # 1. frames: the frame object against the rest, short clean outline (no texture prior; frames are proud objects)
    for p, col in FRAME.items():
        region = per == p; fixed = prot.copy()
        A = region & frm0
        print(geo.NAMES[p], "frame faces", int(A.sum()), flush=True)
        V, F, L, (region, fixed, par, per, prot, keep, frm0, wasA), A = snap.snap(V, F, L, A, region, fixed, [par, per, prot, keep, frm0, A.copy()], R=1.5, eps=0.1, fixed_cost=False)
        L = relabel(V, F, L, A, wasA, col, region & ~fixed & ~(L == HAIR[p]))
        frm0 = (frm0 & ~region) | A
    # 2. the girl's hair strands beside her elbow that the person map gives to grandma (r14-girl-2)
    cen = V[F].mean(1); spot = np.array([-5.3, -9.0, 42.3])
    dist = np.linalg.norm(cen - spot, axis=1)
    region = (dist < 5.2) & (((per == 3) & (L == geo.BLACK)) | (per == 1)); fixed = prot | frm0 | (dist > 4.6)
    A = region & (per == 3) & (L == geo.BLACK) & ~fixed
    perfix = np.zeros(len(F), bool)
    for it in range(2):
        V, F, L, (region, fixed, par, per, prot, keep, frm0, wasA, perfix), A = snap.snap(V, F, L, A, region, fixed, [par, per, prot, keep, frm0, A.copy(), perfix], R=2.5, eps=0.05, fixed_side=(per == 3) & (L == geo.BLACK))
        A |= wasA
        L[A] = geo.BLACK
        perfix |= A & (per == 1)
    print("girl hair faces under grandma's person id now black:", int(perfix.sum()))
    np.save("person_fix_grandma_to_girl_parents.npy", np.unique(par[perfix]))
    # 3. specks
    r13 = np.load(geo.C / "whole" / "final_cut.npz"); rp = np.load(geo.C / "views" / "reg_protect_final.npy")
    designed = np.isin(par, np.unique(r13["parent"][rp])) | prot | frm0
    for rnd in range(2):
        L = despeck(V, F, L, per, designed, 0.8)
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=keep, frm0=frm0, perfix=perfix)
