import sys, time, os, numpy as np
sys.path.insert(0, '.')
import r6, crop, csmooth
from scipy.spatial import cKDTree
sig_h, sig_b, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
d = r6.load('../color_r6/out/groom.npz')
BROWS = np.array([[18.5, -14.0, 106.5], [31.0, -16.5, 108.5]])

def design_prot(sub, grow=1.5):
    """protected faces that belong to the eye design: protected non-skin faces + protected faces within grow mm of them"""
    V, F, L, P = sub['v'], sub['f'], sub['l'], sub['protect']
    cen = V[F].mean(1)
    core = P & (L != r6.SKIN)
    out = core.copy()
    pi = np.flatnonzero(P & ~core)
    if len(pi) and core.any():
        dd, _ = cKDTree(cen[core]).query(cen[pi], distance_upper_bound=grow)
        out[pi[np.isfinite(dd)]] = True
    return out

def run(sub, zlo, zhi, sig, name, excl_brows=True, speck=0.3):
    cen = sub['v'][sub['f']].mean(1)
    dp = design_prot(sub)
    p0 = None
    reg = (cen[:, 2] > zlo) & (cen[:, 2] < zhi)
    L = r6.clean_specks(sub['v'], sub['f'], sub['l'], reg, [r6.BLACK, r6.SKIN], speck, keep=dp | sub['cap'])
    sub = dict(sub); sub['l'] = L
    def sel(c):
        if c['length'] < 3: return False
        if excl_brows:
            dd = np.min(np.linalg.norm(c['P'][:, None] - BROWS[None], axis=2), 1)
            if (dd < 6.0).all(): return False
        return True
    s2, info = csmooth.smooth_line(sub, reg, r6.BLACK, r6.SKIN, sigma=sig, select=sel, name=name, fixed=dp)
    for c in info.get('chains', []): print('   ', c)
    # restore the original protect flags (children inherit through the cut via the protect array -> map back)
    s2['protect'] = s2['protect']  # dp children
    return s2, p0

t = time.time()
P0 = {}
def fh(sub):
    s2, p0 = run(sub, 99.5, 125, sig_h, 'hair')
    return s2
# keep original protect: run cut on a copy carrying the real protect as an extra field via src trick is complex; simpler:
# swap protect to the real mask after (faces split inherit by index through cut arrays) -> use 'cap' untouched
d0p = d['protect'].copy()
d, _ = crop.on_crop(d, (29, -3, 107), 20.0, fh)
def fb(sub):
    s2, p0 = run(sub, 84, 99.5, sig_b, 'beard', excl_brows=False)
    return s2
d, _ = crop.on_crop(d, (27, -6, 92), 15.0, fb)
os.makedirs(out, exist_ok=True)
r6.save(out + '/groom.npz', d); print('total', time.time() - t)
