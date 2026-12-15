"""Strand-continuity gate (shared, any job).  Owner circle class (krishna r1d, 2026-12-15): "each bead strand is ONE
colour along its whole length" -- gold beads inside a green strand, and a strand that switches colour mid-way at a
junction.  bump_gate looks at one bead at a time and cannot see this.

  beads   = bump_gate bumps (clay parts that are small and stand out: beads, studs), area BEAD_MIN..BEAD_MAX mm2,
            colour = the part's majority label, radius r = sqrt(area / 2 pi) (visible half sphere)
  chain   = each bead keeps at most TWO strand neighbours: among the beads whose centres are closer than
            GAP x (ri + rj) and whose radii differ by less than SIZE x, the pair that is most nearly opposite (a strand
            runs straight through a bead); an edge stays only when both beads keep each other; chains = components
  finding = a chain of >= MIN_CHAIN beads whose majority colour covers >= MAJ_SHARE of its beads, with a RUN of
            <= MAX_RUN beads of another colour (inside the chain = odd bead; at a chain end = the strand turns colour)
            printable = the run's beads carry >= 0.2 mm2 of the other colour
  switch  = a chain with no colour >= MAJ_SHARE (e.g. 3 gold + 3 green): reported, fixed only by --set (art decides)
  --fix OUT  recolour the faces of every flagged run bead that carry the run colour to the chain colour (only bead
            parts, only inside --box if given); --only-labels limits which labels a fix may change (e.g. gold)
usage: strand_gate.py MESH.npz --palette "skin=#..,..." [--parts parts.npz] [--json out.json] [--fix out.npz]
       [--box x0,y0,z0,x1,y1,z1 ...] [--only-labels gold] [--max-run 3]   exit 1 when a printable finding exists"""
import argparse, json, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))


def chains(cent, rad, gap=1.35, size=1.5):
    n = len(cent); tree = cKDTree(cent)
    keep = [set() for _ in range(n)]
    for i in range(n):
        js = [j for j in tree.query_ball_point(cent[i], gap * 2 * rad[i] * size) if j != i]
        js = [j for j in js if np.linalg.norm(cent[j] - cent[i]) < gap * (rad[i] + rad[j])
              and max(rad[i], rad[j]) / max(min(rad[i], rad[j]), 1e-9) < size]
        if not js:
            continue
        d = cent[js] - cent[i]; dn = d / np.linalg.norm(d, axis=1, keepdims=True)
        dist = np.linalg.norm(d, axis=1) / (rad[i] + rad[js])
        if len(js) == 1:
            keep[i] = {js[0]}; continue
        best, pair = 1e9, None
        for a in range(len(js)):
            for b in range(a + 1, len(js)):
                sc = float(dn[a] @ dn[b]) + 0.5 * (dist[a] + dist[b])       # most opposite, then closest
                if sc < best:
                    best, pair = sc, (js[a], js[b])
        # a strand end: the best pair must be roughly opposite (> 110 deg), else keep only the nearest
        if pair is not None and float(dn[js.index(pair[0])] @ dn[js.index(pair[1])]) < -0.34:
            keep[i] = set(pair)
        else:
            keep[i] = {js[int(np.argmin(dist))]}
    rows, cols = [], []
    for i in range(n):
        for j in keep[i]:
            if i in keep[j]:
                rows.append(i); cols.append(j)
    G = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n))
    k, comp = connected_components(G, directed=False)
    adj = [[j for j in keep[i] if i in keep[j]] for i in range(n)]
    return comp, adj


def order(members, adj):
    """beads of one chain in strand order (start at an end if there is one)."""
    ms = set(members)
    ends = [m for m in members if len([j for j in adj[m] if j in ms]) <= 1]
    start = ends[0] if ends else members[0]
    seq, prev, cur = [start], None, start
    while True:
        nx = [j for j in adj[cur] if j in ms and j != prev and j not in seq]
        if not nx:
            break
        prev, cur = cur, nx[0]; seq.append(cur)
    return seq


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mesh"); ap.add_argument("--palette", required=True); ap.add_argument("--parts"); ap.add_argument("--json")
    ap.add_argument("--bead-min", type=float, default=0.5); ap.add_argument("--bead-max", type=float, default=25.0)
    ap.add_argument("--gap", type=float, default=1.35); ap.add_argument("--size", type=float, default=1.5)
    ap.add_argument("--min-chain", type=int, default=5); ap.add_argument("--maj-share", type=float, default=0.6)
    ap.add_argument("--max-run", type=int, default=3)
    ap.add_argument("--fix"); ap.add_argument("--box", nargs="*", default=[]); ap.add_argument("--only-labels", default="")
    ap.add_argument("--set", nargs="*", default=[], help="X,Y,Z=COLOUR:chain|part  the strand (chain) of the bead nearest "
                    "the point, or the clay part nearest it, takes COLOUR (the art's strand colour); skin faces never change")
    a = ap.parse_args(argv)
    import clay_parts as CP
    from qa_az.core import Palette
    from bump_gate import bumps
    pl = Palette.parse(a.palette); names = list(pl.names); nl = len(names)
    P = CP.load_part(a.mesh); L = P.L.astype(np.int64)
    if a.parts and Path(a.parts).exists() and len(np.load(a.parts)["part"]) == len(L):
        part = np.load(a.parts)["part"]
    else:
        part, _, _ = CP.clay_parts(P, 25.0, 0.10, 0.15)
        if a.parts:
            np.savez_compressed(a.parts, part=part)
    B = bumps(P, part, L, nl)
    ids = np.flatnonzero(B["is_bump"] & (B["area"] >= a.bead_min) & (B["area"] <= a.bead_max))
    cent = B["cent"][ids]; rad = np.sqrt(B["area"][ids] / (2 * np.pi)); col = B["maj"][ids]
    comp, adj = chains(cent, rad, a.gap, a.size)
    findings, fix_parts = [], {}
    for c in np.unique(comp):
        mem = np.flatnonzero(comp == c)
        if len(mem) < a.min_chain:
            continue
        seq = order(list(mem), adj)
        cs = col[seq]; vals, cnt = np.unique(cs, return_counts=True); mj = int(vals[cnt.argmax()])
        if len(vals) == 1:
            continue
        if cnt.max() / len(seq) < a.maj_share:      # no clear strand colour: the strand switches colour (art decides)
            runs = [names[int(cs[0])]] + [names[int(cs[q])] for q in range(1, len(cs)) if cs[q] != cs[q - 1]]
            findings.append(dict(type="strand_colour_switch", chain_beads=len(seq), runs=runs,
                                 at=[round(float(v), 2) for v in cent[seq].mean(0)], parts=[int(ids[q]) for q in seq],
                                 printable=True, fix="--set X,Y,Z=COLOUR:chain (art decides the strand colour)"))
            continue
        k = 0
        while k < len(seq):
            if cs[k] == mj:
                k += 1; continue
            e = k
            while e < len(seq) and cs[e] != mj:
                e += 1
            run = seq[k:e]
            if len(run) <= a.max_run:
                rl = sorted(set(int(x) for x in cs[k:e]))
                other = float(sum(B["H"][ids[q]][int(col[q])] for q in run))
                findings.append(dict(type="strand_colour_run", chain_colour=names[mj], chain_beads=len(seq),
                                     run_colour=[names[x] for x in rl], run_beads=len(run),
                                     where="end" if (k == 0 or e == len(seq)) else "inside",
                                     at=[round(float(v), 2) for v in cent[run].mean(0)], parts=[int(ids[q]) for q in run],
                                     run_mm2=round(other, 3), printable=bool(other >= 0.2)))
                for q in run:
                    fix_parts[int(ids[q])] = mj
            k = e
    pr = [f for f in findings if f["printable"]]
    print(f"strand_gate {a.mesh}: {len(ids)} beads, {len(np.unique(comp))} chains; {len(findings)} colour runs "
          f"({len(pr)} printable)")
    for f in findings:
        print("  ", json.dumps(f))
    out = dict(beads=int(len(ids)), findings=findings, result="FAIL" if pr else "PASS")
    if a.fix:
        boxes = [np.array([float(x) for x in b.split(",")]).reshape(2, 3) for b in a.box]
        only = [names.index(x) for x in a.only_labels.split(",") if x]
        L2 = L.copy(); changed = 0.0; done = []
        for p, mj in fix_parts.items():
            c = B["cent"][p]
            if boxes and not any(np.all(c >= bx[0]) and np.all(c <= bx[1]) for bx in boxes):
                continue
            m = (part == p) & (L2 != mj) & (L2 != names.index("skin") if "skin" in names else True)
            if only:
                m &= np.isin(L2, only)
            changed += float(P.area[m].sum()); L2[m] = mj; done.append(p)
        sets = []
        for st in a.set:
            xyz, rest = st.split("="); colour, kind = (rest.split(":") + ["chain"])[:2]
            pt = np.array([float(v) for v in xyz.split(",")]); lab = names.index(colour)
            if kind == "chain":
                q = int(np.argmin(np.linalg.norm(cent - pt, axis=1))); tp = [int(ids[k]) for k in np.flatnonzero(comp == comp[q])]
            else:
                tp = [int(np.argmin(np.linalg.norm(B["cent"] - pt, axis=1)))]
            ch = np.isin(part, tp) & (L2 != lab) & (L2 != (names.index("skin") if "skin" in names else -1))
            if only:
                ch &= np.isin(L2, only)
            sets.append(dict(set=st, parts=tp, changed_mm2=round(float(P.area[ch].sum()), 3),
                             from_mm2={names[k]: round(float(P.area[ch & (L2 == k)].sum()), 3) for k in range(nl) if (ch & (L2 == k)).any()}))
            changed += float(P.area[ch].sum()); L2[ch] = lab
            print("  set", json.dumps(sets[-1]))
        out["sets"] = sets
        z = dict(np.load(a.mesh)); z["l"] = L2.astype(z["l"].dtype)
        np.savez(a.fix, **z)
        out["fix"] = dict(parts=done, changed_mm2=round(changed, 3))
        print(f"  fix -> {a.fix}: {len(done)} beads, {changed:.3f} mm2 recoloured")
    if a.json:
        json.dump(out, open(a.json, "w"), indent=1)
    print("=>", out["result"])
    return 1 if pr else 0


if __name__ == "__main__":
    sys.exit(main())
