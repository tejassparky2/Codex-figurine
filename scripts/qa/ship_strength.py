"""ship_strength.py PART.npz|PART.3mf [...] [--tilt-x DEG] [--rod] [--json OUT] : would the figure's own weight snap it at the ankles (or neck, waist)
when the parcel is dropped?  Exit 1 = FAIL.

Why (owner 2026-12-24, kurta boy: "It delivered broken make sure it won't happens again please"): one shoe stayed glued on the base and the leg
came off at the ankle.  fragile_gate.py cannot see this: it tests parts thinner than 3.5 mm, and an ankle is thicker than that.  What breaks an ankle is
the weight above it (big head, long lever) on a small, mostly hollow section.

How: the solid is cut every 0.5 mm of height (standing pose, feet at the bottom).  Plastic really printed in a cut = the walls (--walls x --line) full, the
inside at --infill, height ranges set to 100 % in the 3MF full.  For a knock from the side it stands worst against:
    moment per g = weight above x (its centre height - cut height);  resistance = strength x section modulus of the legs together.
The result is the shock, in g, that snaps the weakest height.  It is a RULER, not a promise: use it to compare models (reference = the kurta boy, which broke).
A figure that stands on a wide seat or a skirt down to the floor has a big section there and passes by itself."""
import argparse, json, re, sys, zipfile
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import fragile_gate as FG

MIN_G = 120.0        # twice the kurta boy, which snapped in the parcel (61); most others we made read 124 to over 1000; the elf reads 58 (hand delivery, no report), dad of 4 reads 79 alone (glued between the others)
RHO = 1.24e-3        # g / mm3, PLA
SIGMA = 25.0         # MPa, PLA pulled apart between layers (the weak direction of an upright leg)
TILTED = 1.5         # printed at 45 deg the layers no longer cross the leg square: about this much stronger (assumed, not measured by us)


def solid_ranges(p):
    """Height ranges (plate Z) that the 3MF prints with 100 % infill, and its walls / infill."""
    walls, infill, out = None, None, []
    if Path(p).suffix.lower() != ".3mf": return walls, infill, out
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if n.endswith("project_settings.config"):
                j = json.loads(z.read(n)); w = j.get("wall_loops"); d = j.get("sparse_infill_density")
                walls = int(w[0] if isinstance(w, list) else w) if w else None; d = d[0] if isinstance(d, list) else d
                infill = float(str(d).rstrip("%")) / 100 if d else None
            if n.endswith("layer_config_ranges.xml"):
                for a, b, body in re.findall(r'<range min_z="([\d.]+)" max_z="([\d.]+)"[^>]*>(.*?)</range>', z.read(n).decode(), re.S):
                    g = re.search(r'sparse_infill_density">\s*([\d.]+)%?', body)
                    if g and float(g.group(1)) >= 99: out.append((float(a), float(b)))
    return walls, infill, out


def measure(V, F, walls, line, infill, bands, vx=.25, tilt=0.0, zmin=3.0):
    """Rows bottom to top.  A cut counts only what stands on the ground (a skirt hem or a hanging hand carries nothing); all legs in a cut work together
    as one section, and the weakest of 12 knock directions is taken."""
    S, org = FG.voxelize(V, F, vx); lab, n = ndi.label(S)
    if n > 1: S = lab == 1 + np.argmax(np.bincount(lab.ravel())[1:])
    nx, ny, nz = S.shape; zc = org[2] + (np.arange(nz) + .5) * vx; k0 = int(np.flatnonzero(S.any((0, 1)))[0]); z0 = zc[k0] - vx / 2; t = walls * line
    D = np.empty(S.shape, np.float32)
    for k in range(nz):
        E = ndi.distance_transform_edt(S[:, :, k]) * vx - vx / 2; D[:, :, k] = np.where(E < t, 1.0, infill) * S[:, :, k]
    if bands and not tilt:
        for lo, hi in bands: m = (zc - z0 >= lo) & (zc - z0 <= hi); D[:, :, m] = S[:, :, m]
    r = max(1, int(round(.8 / vx))); up = S.copy(); dn = S.copy()                  # top and bottom skins, 0.8 mm
    for i in range(1, r + 1): up[:, :, :-i] &= S[:, :, i:]; up[:, :, -i:] = False; dn[:, :, i:] &= S[:, :, :-i]; dn[:, :, :i] = False
    D[S & ~(up & dn)] = 1
    X = org[0] + (np.arange(nx) + .5) * vx; Y = org[1] + (np.arange(ny) + .5) * vx
    m = D.sum((0, 1)) * vx ** 3 * RHO; mz = np.cumsum((m * zc)[::-1])[::-1]; M = np.cumsum(m[::-1])[::-1]
    rows, below = [], None; step = max(1, int(round(.5 / vx))); th = np.radians(np.arange(0, 180, 15))
    for k in range(k0, nz - 1):
        L, c = ndi.label(S[:, :, k], np.ones((3, 3)))
        if zc[k] - z0 > 1.0: hit = np.unique(L[below]); g = np.isin(L, hit[hit > 0])
        else: g = S[:, :, k]
        below = g
        if zc[k] - z0 < zmin or (k - k0) % step or not g.any() or M[k + 1] <= 0: continue
        ii, jj = np.nonzero(g); d = D[ii, jj, k].astype(float); x, y = X[ii], Y[jj]; cx, cy = (d * x).sum() / d.sum(), (d * y).sum() / d.sum(); W = np.inf
        for q in th:
            u = (x - cx) * np.cos(q) + (y - cy) * np.sin(q); W = min(W, (d * u * u).sum() * vx * vx / (np.abs(u).max() + vx / 2))
        lever = mz[k + 1] / M[k + 1] - zc[k]
        if lever <= 1: continue
        parts = [(round(float(X[a].mean()), 1), round(float(Y[b].mean()), 1), round(len(a) * vx * vx, 1)) for a, b in (np.nonzero(L == i) for i in np.unique(L[g]))]
        rows.append(dict(z=round(float(zc[k] - z0), 2), area=round(len(ii) * vx * vx, 1), plastic=round(float(d.sum()) * vx * vx, 1), W=round(float(W), 1), grams=round(float(M[k + 1]), 1),
                         lever=round(float(lever), 1), g=round(float(SIGMA * (TILTED if abs(tilt) >= 40 else 1) * W / (M[k + 1] * 9.81e-3 * lever)), 1), parts=parts))
    return rows, float(M[0])


def weakest(f, tilt=0.0, below=.35):
    """The weakest height in the lowest part of a print file, or None for a part too low to be a standing figure."""
    w, d, bands = solid_ranges(f); V, F, _, _ = FG.load_model(f); V = FG.tilt_x(V, -tilt) if tilt else V; H = float(np.ptp(V[:, 2]))
    if H < 60: return None
    rows, _ = measure(V, F, w or 3, .42, d if d is not None else .1, bands, tilt=tilt); return min((r for r in rows if r["z"] <= below * H), key=lambda r: r["g"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("files", nargs="+"); ap.add_argument("--tilt-x", type=float, default=0.0, help="the 3MF is tilted by this many degrees (-45): stand it up again")
    ap.add_argument("--walls", type=int); ap.add_argument("--line", type=float, default=.42); ap.add_argument("--infill", type=float); ap.add_argument("--min-g", type=float, default=MIN_G); ap.add_argument("--below", type=float, default=.35, help="look only in the lowest part of the height (ankles, shins)")
    ap.add_argument("--json"); ap.add_argument("--all", action="store_true", help="print every height"); a = ap.parse_args(); res = {}; bad = 0
    for f in a.files:
        w, d, bands = solid_ranges(f); V, F, _, _ = FG.load_model(f); V = FG.tilt_x(V, -a.tilt_x) if a.tilt_x else V
        rows, g = measure(V, F, a.walls or w or 3, a.line, a.infill if a.infill is not None else (d if d is not None else .1), bands, tilt=a.tilt_x)
        H = float(np.ptp(V[:, 2])); low = [r for r in rows if r["z"] <= a.below * H]; b = min(low, key=lambda r: r["g"]); hi = [r for r in rows if r["z"] > a.below * H and r["z"] < .8 * H]; nk = min(hi, key=lambda r: r["g"]) if hi else None; ok = b["g"] >= a.min_g; bad += not ok
        print(f"{Path(f).name}: {H:.0f} mm, {g:.0f} g, weakest at {b['z']} mm: {len(b['parts'])} part(s) {b['parts']}, section {b['area']} mm2 ({b['plastic']} printed), {b['grams']:.0f} g above, lever {b['lever']:.0f} mm -> snaps at about {b['g']:.0f} g" + (f"  {'PASS' if ok else 'FAIL'} (needs {a.min_g:.0f})" if a.min_g else ""))
        if nk: print(f"    higher up (waist, neck): weakest at {nk['z']} mm, section {nk['area']} mm2, {nk['grams']:.0f} g above -> about {nk['g']:.0f} g")
        if a.all:
            for r in rows: print("   ", r)
        res[str(f)] = dict(height=H, grams=g, weakest=b, rows=rows)
    if a.json: Path(a.json).write_text(json.dumps(res, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == "__main__": main()
