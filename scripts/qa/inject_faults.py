"""inject_faults.py: put KNOWN colour faults into an accepted figurine, so every checker can be calibrated with
unlimited truth (roadmap "Fable review": injected-fault gate).  The owner accepted GOOD.npz, so whatever a checker
reports on it that is not an injected fault is a false alarm.

Fault classes, sized for a 0.4 mm nozzle / 0.16 mm layer (all sizes in print mm, drawn at random per fault):
  leak        a blob of colour A 0.5-3 mm across pushed over an A|B edge into B
  halo        a rim of colour A 0.3-0.6 mm wide along 3-8 mm of an A|B edge, on B's side
  wrong_part  a small part (1-40 mm2: a clay part with --parts, else a same-colour piece) recoloured to a colour
              that is NOT its main neighbour (prefers another neighbour's colour: robe colour on the fingers)
  deleted     a small part (0.5-20 mm2) merged into its main neighbour (a button, a lash, a tooth row gone)
  jitter      an A|B edge made wavy over 3-8 mm: amplitude 0.2-0.6 mm, period 0.6-1.5 mm (a jagged edge)
  strand      1-2 lines of colour A, 0.3 mm wide and 2-6 mm long, running from an A|B edge into B

usage:
  python scripts/qa/inject_faults.py GOOD.npz OUT_DIR [--classes leak,halo,wrong_part,jitter,deleted,strand]
         [--n 20] [--seed 0] [--parts PARTS.npz] [--spacing 4] [--zone x0,x1,y0,y1,z0,z1]
  python scripts/qa/inject_faults.py score TRUTH.json FINDINGS.json [...] [--baseline GOOD_FINDINGS.json] [--tol 0.3]
OUT_DIR/<stem>__<class>.npz: GOOD with n faults of ONE class (every per-face key of GOOD is kept).
OUT_DIR/truth.json: {"good", "classes": {class: {"file", "faults": [{"class", "faces", "area_mm2", "at", "from",
  "to", "size"}]}}}.  --zone keeps the faults inside a box (the face, for the face-first goal).
score: FINDINGS = scripts/qa/wrong_colour.py --findings-json output ({"findings": [{"type", "fixture", "faces",
  "area_mm2", "printable"}]}; "fixture" = the faulty file's stem, the default).  A fault is CAUGHT when a printable
  finding shares a face with it, or lies within --tol mm of it with >= 20 % of its own faces.  A FALSE ALARM is a
  printable finding touching no fault; with --baseline, those that the GOOD model already had are counted apart.
  Prints recall per class and false alarms per model, writes OUT (--out) as JSON; exit 0 always (a measurement).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
from qa_az.core import components  # noqa: E402
import clay_parts as CP  # noqa: E402

CLASSES = ("leak", "halo", "wrong_part", "jitter", "deleted", "strand")


class Ctx:
    def __init__(self, P, rng, parts=None, zone=None, big_mm2=5.0):
        self.P = P; self.rng = rng; self.L = P.L.copy(); n = len(P.F)
        E = P.edges(); self.fa, self.fb = E["fa"], E["fb"]
        self.el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1)
        self.mid = (P.V[E["e"][:, 0]] + P.V[E["e"][:, 1]]) / 2
        self.G = sparse.coo_matrix((np.ones(2 * len(self.fa), np.int8), (np.r_[self.fa, self.fb], np.r_[self.fb, self.fa])),
                                   shape=(n, n)).tocsr()
        self.tree = cKDTree(P.cent)
        same = self.L[self.fa] == self.L[self.fb]
        self.nc, self.comp = components(n, self.fa[same], self.fb[same])
        self.carea = np.bincount(self.comp, P.area, self.nc)
        self.clab = np.zeros(self.nc, np.int64); self.clab[self.comp] = self.L
        b = ~same & (self.carea[self.comp[self.fa]] >= big_mm2) & (self.carea[self.comp[self.fb]] >= big_mm2)
        self.inz = np.ones(n, bool)
        if zone is not None:
            z = np.asarray(zone, float).reshape(3, 2)
            self.inz = ((P.cent >= z[:, 0]) & (P.cent <= z[:, 1])).all(1)
            b &= self.inz[self.fa]
        if "ignore" in P.extra:
            b &= ~P.extra["ignore"].astype(bool)[self.fa]
        self.bidx = np.flatnonzero(b)                    # edges on a real boundary between two big pieces
        self.bsame = ~same
        self.parts = parts
        self.used = []                                   # (centre, radius) of the faults placed so far

    def free(self, p, spacing):
        return all(np.linalg.norm(p - c) > spacing + r for c, r in self.used)

    def site(self, spacing):
        """a random boundary edge away from earlier faults -> (edge id, p, face on side A, face on side B)."""
        for _ in range(400):
            if not len(self.bidx):
                return None
            e = int(self.rng.choice(self.bidx))
            p = self.mid[e]
            if not self.free(p, spacing):
                continue
            fa, fb = int(self.fa[e]), int(self.fb[e])
            if self.rng.random() < 0.5:
                fa, fb = fb, fa
            return e, p, fa, fb
        return None

    def ball(self, c, r):
        return np.asarray(self.tree.query_ball_point(c, r), np.int64)

    def connected(self, idx, seed):
        """the faces of idx connected (inside idx) to the face nearest the seed point."""
        if not len(idx):
            return idx
        sub = self.G[idx][:, idx]
        _, lab = connected_components(sub, directed=False)
        j = int(np.argmin(np.linalg.norm(self.P.cent[idx] - seed, axis=1)))
        return idx[lab == lab[j]]

    def local_mids(self, p, r, A, B):
        e = self.bidx[np.linalg.norm(self.mid[self.bidx] - p, axis=1) <= r]
        la, lb = self.L[self.fa[e]], self.L[self.fb[e]]
        return self.mid[e[((la == A) & (lb == B)) | ((la == B) & (lb == A))]]


def f_leak(c, spacing):
    s = c.site(spacing)
    if s is None:
        return None
    _, p, fa, fb = s
    A, B = int(c.L[fa]), int(c.L[fb])
    size = c.rng.uniform(0.5, 3.0)
    d = c.P.cent[fb] - c.P.cent[fa]; d /= max(np.linalg.norm(d), 1e-12)
    ctr = p + d * size * 0.4
    idx = c.ball(ctr, size / 2)
    idx = idx[c.L[idx] == B]
    idx = c.connected(idx, p)
    return dict(faces=idx, to=A, frm=B, at=p, size=dict(across_mm=size))


def f_halo(c, spacing):
    s = c.site(spacing)
    if s is None:
        return None
    _, p, fa, fb = s
    A, B = int(c.L[fa]), int(c.L[fb])
    w = c.rng.uniform(0.3, 0.6); ln = c.rng.uniform(3.0, 8.0)
    mids = c.local_mids(p, ln / 2 + w, A, B)
    idx = c.ball(p, ln / 2)
    idx = idx[c.L[idx] == B]
    if not len(idx) or not len(mids):
        return None
    d = cKDTree(mids).query(c.P.cent[idx])[0]
    idx = c.connected(idx[d <= w], p)
    return dict(faces=idx, to=A, frm=B, at=p, size=dict(width_mm=w, length_mm=ln))


def f_jitter(c, spacing):
    s = c.site(spacing)
    if s is None:
        return None
    _, p, fa, fb = s
    A, B = int(c.L[fa]), int(c.L[fb])
    amp = c.rng.uniform(0.2, 0.6); ln = c.rng.uniform(3.0, 8.0); per = c.rng.uniform(0.6, 1.5); ph = c.rng.uniform(0, 6.283)
    mids = c.local_mids(p, ln / 2 + amp, A, B)
    idx = c.ball(p, ln / 2)
    idx = idx[(c.L[idx] == A) | (c.L[idx] == B)]
    if len(mids) < 4 or not len(idx):
        return None
    d = cKDTree(mids).query(c.P.cent[idx])[0]
    near = d <= amp
    idx, d = idx[near], d[near]
    ax = np.linalg.svd(mids - mids.mean(0), full_matrices=False)[2][0]
    sc = (c.P.cent[idx] - p) @ ax
    taper = np.cos(np.clip(sc / (ln / 2), -1, 1) * np.pi / 2) ** 2
    t = amp * np.sin(2 * np.pi * sc / per + ph) * taper
    sd = np.where(c.L[idx] == B, d, -d)
    new = np.where(sd > t, B, A)
    ch = new != c.L[idx]
    return dict(faces=idx[ch], to=new[ch], frm=-1, at=p, size=dict(amp_mm=amp, period_mm=per, length_mm=ln), pair=[A, B])


def f_strand(c, spacing):
    s = c.site(spacing)
    if s is None:
        return None
    _, p, fa, fb = s
    A, B = int(c.L[fa]), int(c.L[fb])
    ln = c.rng.uniform(2.0, 6.0); w = 0.3; k = int(c.rng.integers(1, 3))
    n = c.P.normal[fb]
    d = c.P.cent[fb] - c.P.cent[fa]; d -= n * (d @ n); d /= max(np.linalg.norm(d), 1e-12)
    side = np.cross(n, d)
    out = []
    for i in range(k):
        o = p + side * (0.7 * i)
        idx = c.ball(o + d * ln / 2, ln / 2 + w)
        idx = idx[c.L[idx] == B]
        if not len(idx):
            continue
        r = c.P.cent[idx] - o
        tpar = np.clip(r @ d, 0, ln)
        dist = np.linalg.norm(r - tpar[:, None] * d, axis=1)
        out.append(c.connected(idx[dist <= w / 2], o))
    if not out:
        return None
    return dict(faces=np.unique(np.concatenate(out)), to=A, frm=B, at=p, size=dict(width_mm=w, length_mm=ln, strands=k))


def _small_piece(c, spacing, lo, hi, use_parts):
    P = c.P
    if use_parts and c.parts is not None:
        ids = c.parts; area = np.bincount(ids, P.area)
    else:
        ids = c.comp; area = c.carea
    cand = np.flatnonzero((area >= lo) & (area <= hi))
    c.rng.shuffle(cand)
    for g in cand[:300]:
        idx = np.flatnonzero(ids == g)
        if not c.inz[idx].all():
            continue
        lab = np.bincount(c.L[idx]).argmax()
        if (c.L[idx] != lab).mean() > 0.05:
            continue
        p = P.cent[idx].mean(0)
        if not c.free(p, spacing):
            continue
        m = np.zeros(len(P.F), bool); m[idx] = True
        e = m[c.fa] ^ m[c.fb]
        o = np.where(m[c.fa[e]], c.fb[e], c.fa[e])
        nb = np.bincount(c.L[o], c.el[e], int(c.L.max()) + 1)
        return idx, int(lab), nb, p
    return None


def f_deleted(c, spacing):
    r = _small_piece(c, spacing, 0.5, 20.0, False)
    if r is None:
        return None
    idx, lab, nb, p = r
    nb[lab] = 0
    if nb.sum() <= 0:
        return None
    return dict(faces=idx, to=int(nb.argmax()), frm=lab, at=p, size=dict(area_mm2=float(c.P.area[idx].sum())))


def f_wrong_part(c, spacing):
    r = _small_piece(c, spacing, 1.0, 40.0, True)
    if r is None:
        return None
    idx, lab, nb, p = r
    nb0 = nb.copy(); nb0[lab] = 0
    main = int(nb0.argmax()) if nb0.sum() > 0 else -1
    K = int(c.L.max()) + 1
    opts = [k for k in np.argsort(-nb0) if nb0[k] > 0 and k != main and k != lab] or \
        [k for k in range(K) if k not in (lab, main) and (c.L == k).any()]
    if not opts:
        return None
    return dict(faces=idx, to=int(opts[0]), frm=lab, at=p, size=dict(area_mm2=float(c.P.area[idx].sum())))


MAKERS = dict(leak=f_leak, halo=f_halo, wrong_part=f_wrong_part, jitter=f_jitter, deleted=f_deleted, strand=f_strand)


def inject(P, cls, n, rng, parts=None, spacing=4.0, zone=None, min_mm2=0.25):
    """-> (new labels, faults list).  P.L is not changed."""
    c = Ctx(P, rng, parts, zone)
    L = P.L.copy(); faults = []
    tries = 0
    while len(faults) < n and tries < n * 30:
        tries += 1
        r = MAKERS[cls](c, spacing)
        if r is None or not len(r["faces"]):
            continue
        ff = np.asarray(r["faces"], np.int64)
        to = np.broadcast_to(np.asarray(r["to"]), ff.shape)
        ch = L[ff] != to
        ff, to = ff[ch], to[ch]
        a = float(P.area[ff].sum())
        if a < min_mm2:
            continue
        L[ff] = to
        rad = float(np.linalg.norm(P.cent[ff] - r["at"], axis=1).max())
        c.used.append((np.asarray(r["at"], float), rad))
        faults.append(dict(cls=cls, faces=[int(x) for x in ff], area_mm2=a, at=[float(x) for x in r["at"]],
                           radius=rad, frm=int(r["frm"]), to=int(np.bincount(to).argmax()), size=r["size"]))
    for f in faults:
        f["class"] = f.pop("cls"); f["from"] = f.pop("frm")
    return L, faults


def cmd_inject(a):
    t0 = time.time()
    P = CP.load_part(a.good)
    parts = np.load(a.parts)["part"] if a.parts else None
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tp = out / "truth.json"
    truth = json.loads(tp.read_text()) if tp.exists() else dict(good=str(Path(a.good).resolve()), classes={})
    zone = [float(x) for x in a.zone.split(",")] if a.zone else None
    z = np.load(a.good, allow_pickle=False)
    keep = {k: z[k] for k in z.files}
    lkey = [k for k in z.files if k.lower() == "l"][0]
    for i, cls in enumerate(a.classes.split(",")):
        fn = out / f"{Path(a.good).stem}__{cls}.npz"
        if fn.exists() and cls in truth["classes"]:
            print(f"  {fn.name} exists: skipped"); continue
        L, faults = inject(P, cls, a.n, np.random.default_rng(a.seed * 100 + i), parts, a.spacing, zone)
        keep[lkey] = L.astype(z[lkey].dtype)
        np.savez_compressed(fn, **keep)
        truth["classes"][cls] = dict(file=fn.name, faults=faults)
        ar = [f["area_mm2"] for f in faults]
        print(f"  {cls:10s} {len(faults):3d} faults, area median {np.median(ar) if ar else 0:.2f} mm2 "
              f"(min {min(ar) if ar else 0:.2f}, max {max(ar) if ar else 0:.2f})", flush=True)
    tp.write_text(json.dumps(truth))
    print(f"  truth.json written, {time.time() - t0:.1f} s")
    return 0


def score(truth, findings_files, baseline=None, tol=0.3, mesh=None, printable_only=True):
    """-> report dict.  mesh: Part of the good model (for the --tol proximity); None = exact face overlap only."""
    cent = mesh.cent if mesh is not None else None
    by_fix = {}
    for fp in findings_files:
        d = json.loads(Path(fp).read_text())
        for f in d.get("findings", d if isinstance(d, list) else []):
            by_fix.setdefault(str(f.get("fixture", Path(fp).stem)), []).append(f)
    base = []
    if baseline:
        d = json.loads(Path(baseline).read_text())
        base = [set(f["faces"]) for f in d.get("findings", []) if f.get("printable", True) or not printable_only]
    rep = dict(classes={}, tol_mm=tol)
    for cls, e in truth["classes"].items():
        stem = Path(e["file"]).stem
        fs = [f for f in by_fix.get(stem, []) if f.get("printable", True) or not printable_only]
        faults = e["faults"]
        fsets = [np.asarray(f["faces"], np.int64) for f in faults]
        owner = {}
        for i, s in enumerate(fsets):
            for x in s:
                owner[int(x)] = i
        tree = cKDTree(cent[np.concatenate(fsets)]) if cent is not None and fsets else None
        tre_owner = np.concatenate([np.full(len(s), i) for i, s in enumerate(fsets)]) if fsets else np.zeros(0, int)
        caught = np.zeros(len(faults), bool); fa_new = 0; fa_old = 0; on = 0
        for f in fs:
            ff = np.asarray(f["faces"], np.int64)
            hit = {owner[int(x)] for x in ff if int(x) in owner}
            if not hit and tree is not None and len(ff):
                d, j = tree.query(cent[ff], distance_upper_bound=tol)
                okn = np.isfinite(d)
                if okn.mean() >= 0.2:
                    hit = set(tre_owner[j[okn]].tolist())
            if hit:
                on += 1
                caught[list(hit)] = True
            else:
                s = set(ff.tolist())
                if any(len(s & b) >= 0.5 * min(len(s), len(b)) for b in base):
                    fa_old += 1
                else:
                    fa_new += 1
        rep["classes"][cls] = dict(faults=len(faults), caught=int(caught.sum()),
                                   recall=float(caught.mean()) if len(faults) else None, findings=len(fs),
                                   findings_on_faults=on, false_alarms=fa_new + fa_old, false_alarms_new=fa_new,
                                   false_alarms_in_good=fa_old, missed=[i for i in np.flatnonzero(~caught).tolist()],
                                   scored=stem in by_fix)
    return rep


def cmd_score(a):
    files = [Path(x) for x in a.files]
    tp = [f for f in files if "classes" in json.loads(f.read_text())]
    if len(tp) != 1:
        print("score: exactly one truth.json among the files"); return 2
    truth = json.loads(tp[0].read_text())
    mesh = None
    if a.tol > 0 and Path(truth["good"]).exists():
        mesh = CP.load_part(truth["good"])
    rep = score(truth, [f for f in files if f != tp[0]], a.baseline, a.tol, mesh, not a.all_findings)
    print(f"  {'class':10s} faults caught recall | findings on-fault false-alarms (new / already in GOOD)")
    for cls, r in rep["classes"].items():
        if not r["scored"]:
            print(f"  {cls:10s} no findings file for {truth['classes'][cls]['file']}"); continue
        print(f"  {cls:10s} {r['faults']:6d} {r['caught']:6d} {r['recall']:6.2f} | {r['findings']:8d} {r['findings_on_faults']:8d} "
              f"{r['false_alarms']:6d} ({r['false_alarms_new']} / {r['false_alarms_in_good']})")
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=1))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "score":
        ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        ap.add_argument("files", nargs="+", help="truth.json + one findings JSON per faulty file (any order)")
        ap.add_argument("--baseline", help="findings JSON of the GOOD model")
        ap.add_argument("--tol", type=float, default=0.3); ap.add_argument("--out")
        ap.add_argument("--all-findings", action="store_true", help="count sub-printable findings too")
        return cmd_score(ap.parse_args(argv[1:]))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("good"); ap.add_argument("out")
    ap.add_argument("--classes", default=",".join(CLASSES)); ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--parts", help="clay_parts.py output (wrong_part)")
    ap.add_argument("--spacing", type=float, default=4.0, help="min gap between two faults (mm)")
    ap.add_argument("--zone", help="x0,x1,y0,y1,z0,z1: faults only inside this box")
    a = ap.parse_args(argv)
    bad = [c for c in a.classes.split(",") if c not in MAKERS]
    if bad:
        ap.error(f"unknown classes {bad}")
    return cmd_inject(a)


if __name__ == "__main__":
    sys.exit(main())
