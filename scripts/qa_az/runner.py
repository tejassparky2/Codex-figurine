"""qa_az runner: run every check on one coloured part, rank the findings, write qa.json (+ the HTML report)."""
from __future__ import annotations

import json
import time
import traceback
from pathlib import Path

import numpy as np

from .core import Part, Palette, cluster_findings, load_zones
from . import mesh_checks as MC

HERE = Path(__file__).resolve().parent

TITLES = {
    "topology": "1 topology", "labels": "2 labels", "islands": "3 islands", "thin": "3b strands/necks",
    "roughness": "5 edge roughness", "sawtooth": "5b close-up sawtooth", "art": "6 art fidelity",
    "clay": "7 paint follows clay", "eyes": "8 eyes + lash", "contacts": "9 forbidden contacts",
    "hidden": "10 hidden zones", "decode3mf": "11 decoded 3MF", "gcode": "13 as printed (G-code)",
    "regression": "14 regression lock", "autocheck": "autocheck.py (legacy tiles)",
}
DEFAULT_ORDER = ["topology", "labels", "islands", "thin", "roughness", "contacts", "eyes", "sawtooth", "hidden", "clay",
                 "art", "decode3mf", "gcode", "regression"]
FAST = ["topology", "labels", "islands", "thin", "roughness", "contacts", "eyes"]


def load_config(path=None, overrides=None):
    cfg = json.loads((HERE / "default_config.json").read_text())
    cfg.pop("_doc", None)
    if path:
        user = json.loads(Path(path).read_text())
        cfg.update({k: v for k, v in user.items() if not k.startswith("_")})
    if overrides:
        cfg.update(overrides)
    return cfg


def run(model=None, part=None, palette=None, cfg=None, checks=None, threemf=None, gcode=None, sliced=None,
        placement=None, accepted=None, edit_zones=None, declared=None, art=None, out=None, html=True, log=print,
        config_file=None):
    cfg = cfg or load_config()
    t_all = time.time()
    P = part or Part.load(model, palette)
    dec = load_zones(declared)
    zones = load_zones(edit_zones)
    checks = checks or DEFAULT_ORDER
    res = dict(model=str(model or P.name), faces=len(P.F), palette=dict(zip(P.pal.names, P.pal.hexes)), checks={},
               config_file=config_file)
    allf = []
    E = None
    head = None

    def emb():
        nonlocal E
        if E is None:
            from .render import EmbreeIds
            E = EmbreeIds(P.V, P.F)
        return E

    def get_heads():
        nonlocal head
        if head is None:
            from .view_checks import head_frames
            pairs = MC.find_eyes(P, cfg)
            head = head_frames(P, pairs, cfg)
        return head

    def per_head(fn):
        """run a head-based check on every head of the piece; findings joined, metrics per head."""
        hs = get_heads()
        sts, ms, fss = [], [], []
        for h in hs:
            st_, m_, fs_ = fn(h)
            sts.append(st_); ms.append(m_); fss += fs_
        st_ = "FAIL" if "FAIL" in sts else ("ERROR" if "ERROR" in sts else ("WARN" if "WARN" in sts else
                                                                           ("PASS" if "PASS" in sts else sts[0])))
        m_ = ms[0] if len(ms) == 1 else dict(heads=len(hs), per_head=ms,
                                             centres=[np.round(h["centre"], 1).tolist() for h in hs])
        return st_, m_, fss

    for cid in checks:
        t0 = time.time()
        try:
            if cid == "topology":
                st, m, fs = MC.check_topology(P, cfg)
            elif cid == "labels":
                st, m, fs = MC.check_labels(P, cfg)
            elif cid == "islands":
                st, m, fs = MC.check_islands(P, cfg, dec)
            elif cid == "thin":
                st, m, fs = MC.check_thin(P, cfg, dec)
            elif cid == "roughness":
                st, m, fs = MC.check_roughness(P, cfg, dec)
            elif cid == "contacts":
                st, m, fs = MC.check_contacts(P, cfg, dec)
            elif cid == "eyes":
                st, m, fs = MC.check_eyes(P, cfg, dec)
            elif cid == "sawtooth":
                from .view_checks import check_sawtooth
                st, m, fs = per_head(lambda h: check_sawtooth(P, emb(), cfg, h, dec))
            elif cid == "hidden":
                from .view_checks import check_hidden
                first = [True]

                def _hid(h):
                    cov = first[0]; first[0] = False
                    return check_hidden(P, emb(), cfg, h, dec, coverage=cov)
                st, m, fs = per_head(_hid)
            elif cid == "clay":
                if model is None:
                    st, m, fs = "SKIP", dict(note="needs the npz path"), []
                else:
                    from .view_checks import check_clay
                    dj = declared if declared and str(declared).endswith(".json") else None
                    st, m, fs = per_head(lambda h: check_clay(model, P, cfg, h, dj))
            elif cid == "autocheck":
                from .view_checks import check_autocheck
                st, m, fs = check_autocheck(model, P, cfg) if model else ("SKIP", dict(note="needs the npz path"), [])
            elif cid == "art":
                if not art:
                    st, m, fs = "SKIP", dict(note="no --art registration given"), []
                else:
                    from .view_checks import check_art
                    st, m, fs = check_art(P, emb(), cfg, art)
            elif cid == "decode3mf":
                if not threemf:
                    st, m, fs = "SKIP", dict(note="no --3mf given"), []
                else:
                    from .printcheck import check_3mf
                    st, m, fs = check_3mf(P, cfg, threemf)
            elif cid == "gcode":
                if not (gcode and sliced and placement):
                    st, m, fs = "SKIP", dict(note="needs --gcode, --sliced (the 3MF that was sliced) and --placement"), []
                else:
                    from .printcheck import check_gcode
                    st, m, fs = check_gcode(P, cfg, gcode, sliced, placement)
            elif cid == "regression":
                if not accepted:
                    st, m, fs = "SKIP", dict(note="no --accepted round given"), []
                else:
                    A = Part.load(accepted, P.pal)
                    st, m, fs = MC.check_regression(P, cfg, A, zones)
                    del A
            else:
                st, m, fs = "SKIP", dict(note="unknown check"), []
        except Exception as ex:
            st, m, fs = "ERROR", dict(error=repr(ex), trace=traceback.format_exc()[-1500:]), []
        fs = cluster_findings(fs, cfg.get("cluster_mm", 0.8))
        nfail = sum(f.fail for f in fs); nwarn = len(fs) - nfail
        dt = time.time() - t0
        res["checks"][cid] = dict(title=TITLES.get(cid, cid), status=st, metrics=m, n_fail=nfail, n_warn=nwarn,
                                  runtime_s=round(dt, 2))
        log(f"  {TITLES.get(cid, cid):24s} {st:5s} fail {nfail:4d} warn {nwarn:4d}  {dt:6.1f} s  "
            f"{json.dumps({k: v for k, v in m.items() if k not in ('per_pair', 'pairs', 'trace', 'area_by_label')})[:160]}")
        allf += fs
    # designed-feature mask (npz 'protect', e.g. drawn eyes / lashes / brows): the soft checks do not FAIL there,
    # their findings stay as warnings (the eyes check and the regression lock judge the designed features)
    prot = P.extra.get("protect")
    soft = set(cfg.get("protect_soft_checks", ["islands", "thin", "roughness", "sawtooth", "hidden", "clay"]))
    if prot is not None and cfg.get("protect_mode", "warn") == "warn" and allf:
        pr = np.asarray(prot).astype(bool)
        if pr.any():
            from scipy.spatial import cKDTree
            tp = cKDTree(P.cent[pr])
            n_dem = 0
            for f in allf:
                if f.fail and f.check in soft and tp.query(f.at)[0] <= cfg.get("protect_tol_mm", 0.12):
                    f.fail = False; f.extra = dict(f.extra); f.extra["protected"] = True; n_dem += 1
            res["protect_demoted"] = n_dem
            for cid in res["checks"]:
                c = res["checks"][cid]
                c["n_fail"] = sum(1 for f in allf if f.check == cid and f.fail)
                c["n_warn"] = sum(1 for f in allf if f.check == cid and not f.fail)
                if c["status"] == "FAIL" and c["n_fail"] == 0 and cid in soft:
                    c["status"] = "WARN"
    w = cfg.get("check_weight", {})
    for f in allf:
        f.severity = float(f.severity) * float(w.get(f.check, 1.0))
    ranked = sorted(allf, key=lambda f: (not f.fail, -f.severity))
    if cfg.get("seen_views", True) and ranked:
        # how many of the 24 x 3 orbit views see each top finding (first hit, facing), and the best of them
        from .render import visible
        from .view_checks import orbit_dirs
        top = ranked[: cfg.get("seen_top", 300)]
        X = np.array([f.at for f in top], float)
        N = np.array([f.normal if f.normal is not None else P.normal_at(np.asarray(f.at)) for f in top], float)
        cnt = np.zeros(len(top), int); best = np.zeros((len(top), 3)); bcos = np.full(len(top), -2.0)
        for d in orbit_dirs():
            c = -(N @ d)
            v = visible(emb(), P, X + N * 0.01, d, tol=0.1) & (c > 0.25)
            cnt += v
            upd = v & (c > bcos); best[upd] = d; bcos[upd] = c[upd]
        for f, k, b in zip(top, cnt, best):
            f.extra = dict(f.extra); f.extra["seen_views"] = int(k)
            if k:
                f.extra["best_view"] = np.round(b, 3).tolist()
            f.severity = float(f.severity) * (cfg.get("seen_floor", 0.35) + (1 - cfg.get("seen_floor", 0.35)) * min(k, 12) / 12)
        ranked = sorted(allf, key=lambda f: (not f.fail, -f.severity))
    res["ranked"] = ranked
    # spots: failing findings of all checks within spot_mm of each other; several checks agreeing = the strongest sign
    from .core import spots
    S = spots(ranked, cfg.get("spot_mm", 1.0))
    res["spots"] = [dict(rank=k + 1, score=round(sc, 3), checks=ch, n=len(mem), at=list(map(float, ranked[mem[0]].at)),
                         worst=mem[0]) for k, (sc, mem, ch) in enumerate(S)]
    st_all = [c["status"] for c in res["checks"].values()]
    vd = cfg.get("verdict", {})
    if vd.get("mode", "any") == "spots":
        # gate mode: hard checks FAIL the part on any failing finding; the soft (paint-quality) checks only through a
        # spot whose score reaches spot_fail (several checks agreeing on one place, seen from many views)
        hard = set(vd.get("hard", ["topology", "labels", "eyes", "contacts", "art", "decode3mf", "gcode", "regression"]))
        hard_fail = any(c["status"] in ("FAIL", "ERROR") for k, c in res["checks"].items() if k in hard)
        top = res["spots"][0]["score"] if res["spots"] else 0.0
        res["verdict"] = dict(mode="spots", hard_fail=hard_fail, top_spot=top, spot_fail=vd.get("spot_fail", 12.0))
        res["status"] = "FAIL" if (hard_fail or top >= vd.get("spot_fail", 12.0)) else (
            "WARN" if any(s_ in ("FAIL", "WARN") for s_ in st_all) else "PASS")
    else:
        res["status"] = "FAIL" if ("FAIL" in st_all or "ERROR" in st_all) else ("WARN" if "WARN" in st_all else "PASS")
    res["n_fail"] = sum(f.fail for f in allf); res["n_warn"] = len(allf) - res["n_fail"]
    res["runtime_s"] = time.time() - t_all
    if out:
        out = Path(out); out.mkdir(parents=True, exist_ok=True)
        j = {k: v for k, v in res.items() if k != "ranked"}
        j["findings"] = [f.as_dict() for f in ranked]
        j["spots"] = res["spots"]
        (out / "qa.json").write_text(json.dumps(j, indent=1, default=_np))
        if html:
            from .report import write
            write(out, res, emb(), P)
    res["part"] = P
    return res


def _np(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)
