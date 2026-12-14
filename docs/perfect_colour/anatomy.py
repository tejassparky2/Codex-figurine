"""where is the first-pass colouring wrong?  PRED.npz vs accepted TRUTH (same faces).  Error area split by the
distance to the ACCEPTED edge (edge shift vs wrong region), by face zone / body, and by colour pair."""
import sys, json, numpy as np
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/qa"); sys.path.insert(0, "scripts/auto"); sys.path.insert(0, ".")
import clay_parts as CP, edge_lock as EL
truth, pred, name = sys.argv[1], sys.argv[2], sys.argv[3]
zone = [float(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else None
P = CP.load_part(truth); Lt = P.L.copy()
Lp = np.load(pred)["l"].astype(np.int64)
assert len(Lp) == len(Lt)
ign = P.extra["ignore"].astype(bool) if "ignore" in P.extra else np.zeros(len(Lt), bool)
c = EL.Ctx(P)
dist = EL.band_of(c, Lt, 3.0)[0]
A = P.area; ok = ~ign
wrong = ok & (Lp != Lt)
bins = [(0, .1), (.1, .2), (.2, .4), (.4, .8), (.8, 1.5), (1.5, 3.0), (3.0, np.inf)]
def row(m, tag):
    tot = A[m & ok].sum(); w = A[m & wrong].sum()
    s = f"{tag:12s} area {tot:9.0f} mm2  wrong {w:8.1f} ({100 * w / max(tot, 1e-9):5.2f} %)  by distance to the accepted edge:"
    for lo, hi in bins:
        d = np.where(np.isfinite(dist), dist, 99.0)
        s += f"  {lo}-{hi if np.isfinite(hi) else 'inf'}: {A[m & wrong & (d >= lo) & (d < hi)].sum():7.1f}"
    print(s)
    return w
print(name, "faces", len(Lt))
allm = np.ones(len(Lt), bool); row(allm, "ALL")
if zone:
    z = np.array(zone).reshape(3, 2); fz = ((P.cent >= z[:, 0]) & (P.cent <= z[:, 1])).all(1)
    row(fz, "FACE ZONE"); row(~fz, "BODY")
names = json.load(open(truth.replace(".npz", ".json")))["names"]
K = len(names); cm = np.zeros((K, K))
np.add.at(cm, (Lt[wrong], np.clip(Lp[wrong], 0, K - 1)), A[wrong])
d = np.where(np.isfinite(dist), dist, 99.0)
deep = wrong & (d >= 0.2)
cmd = np.zeros((K, K)); np.add.at(cmd, (Lt[deep], np.clip(Lp[deep], 0, K - 1)), A[deep])
o = np.dstack(np.unravel_index(np.argsort(-cmd.ravel()), cmd.shape))[0][:8]
print("  top confusions (accepted -> first pass), printable (> 0.2 mm from the accepted edge) mm2 / all mm2:")
for i, j in o:
    if cmd[i, j] > 0.5: print(f"    {names[i]:>8s} -> {names[j]:8s} {cmd[i, j]:8.1f} / {cm[i, j]:8.1f}")
# printable wrong pieces: connected components of deep-wrong faces, size distribution
from qa_az.core import components
both = deep[c.fa] & deep[c.fb]
nc, comp = components(len(Lt), c.fa[both], c.fb[both])
ca = np.bincount(comp[deep], weights=A[deep], minlength=nc); ca = ca[ca > 0]
print(f"  printable wrong pieces: {len(ca)}; >= 0.25 mm2: {(ca >= .25).sum()}; >= 1 mm2: {(ca >= 1).sum()}; >= 5 mm2: {(ca >= 5).sum()}; "
      f"area in pieces >= 5 mm2: {ca[ca >= 5].sum():.0f} of {ca.sum():.0f} mm2")
