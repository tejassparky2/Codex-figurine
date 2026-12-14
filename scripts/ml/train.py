"""Train and measure the scripts/ml models, leave-one-figurine-out (LOFO).

  python scripts/ml/train.py ctx   WORK [names...]     per cached model: features + sampled training rows (WORK/ctx)
  python scripts/ml/train.py lofo-colour WORK [--groups a,b] [--scales 4,12] [--curve]
                                                      per held-out figurine: train on the OTHER figurines, label the
                                                      held-out one (graph cut), compare with today's auto_colour unary
  python scripts/ml/train.py fit-colour WORK          final model on every figurine -> scripts/ml/models/colour_lgbm.txt

WORK/cache/<name>.npz + .json come from scripts/ml/data.py (the labelled registry).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

# LightGBM threads: owner 2026-12-15 "use the full PC", 10 of 12 (was 6 while other jobs ran); ML_THREADS overrides
NJ = int(__import__("os").environ.get("ML_THREADS", 10))

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "auto")); sys.path.insert(0, str(ROOT))
from ml import colour_model as CM  # noqa: E402

PARAMS = dict(objective="binary", learning_rate=0.06, num_leaves=63, min_data_in_leaf=300, feature_fraction=0.8,
              bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, num_threads=NJ, verbose=-1, seed=0)
ROUNDS = 350


def wait_ram(gb=3.0, log=print):
    """PC rule (freeze 2026-12-14 22:38): never load a big model with < gb GB free; wait 30 s and re-check."""
    import gc
    import subprocess
    gc.collect()
    for _ in range(60):
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-c",
                                  "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB"],
                                 capture_output=True, text=True, timeout=60).stdout.strip()
            free = float(out.replace(",", "."))
        except Exception:
            return
        if free >= gb:
            return
        log(f"    waiting for RAM: {free:.1f} GB free < {gb} GB")
        time.sleep(30)


def sample_faces(M, L, ignore, n_target, rng):
    """half area-weighted uniform, half within 1 mm of a truth boundary (where the decisions are)."""
    from scipy.spatial import cKDTree
    ok = np.flatnonzero(~ignore)
    p = M.area[ok] / M.area[ok].sum()
    a = rng.choice(ok, min(n_target // 2, len(ok)), replace=False, p=p)
    fa, fb = M.fa, M.fb
    bt = (L[fa] != L[fb]) & ~ignore[fa] & ~ignore[fb]
    if bt.any():
        mid = 0.5 * (M.V[M.ev[bt, 0]] + M.V[M.ev[bt, 1]])
        d, _ = cKDTree(mid).query(M.cent[ok], distance_upper_bound=1.0, workers=-1)
        near = ok[d <= 1.0]
        b = rng.choice(near, min(n_target // 2, len(near)), replace=False) if len(near) else np.array([], np.int64)
    else:
        b = np.array([], np.int64)
    return np.unique(np.r_[a, b])


def cmd_ctx(work, names, n_sample=60000):
    work = Path(work); (work / "ctx").mkdir(parents=True, exist_ok=True)
    names = names or sorted(p.stem for p in (work / "cache").glob("*.json"))
    for nm in names:
        o = work / "ctx" / f"{nm}.npz"
        if o.exists():
            continue
        wait_ram()
        t0 = time.time()
        meta = json.loads((work / "cache" / f"{nm}.json").read_text())
        z = np.load(work / "cache" / f"{nm}.npz")
        V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
        ignore = z["ignore"]; protect = z["protect"]
        # the job's colour list = the colours the approved model uses (JOB.yaml / rules "allowed"; the family's
        # circles palette lists brown, which no final face uses, and the k-means then stole the black hair)
        A0 = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
        allowed_l = [k for k in range(len(meta["hexes"])) if A0[(L == k) & ~ignore].sum() > 0]
        print(f"{nm}: {len(F)} faces, colours {[meta['names'][k] for k in allowed_l]}", flush=True)
        ctx = CM.Ctx(V, F, z["frgb"], meta["hexes"], allowed_l=allowed_l, log=lambda m: print(m, flush=True),
                     style=meta.get("style", "pixar"))
        rng = np.random.default_rng(0)
        idx = sample_faces(ctx.M, L, ignore, n_sample, rng)
        X, face, cand = ctx.rows(idx)
        y = (cand == L[idx][face]).astype(np.uint8)
        np.savez(o, X=X, y=y, face=idx[face], cand=cand, G=ctx.G, allowed=np.array(allowed_l), lab=ctx.lab.astype(np.float32), proto=ctx.proto,
                 pal=ctx.pal, share=ctx.share, vote06=ctx.vote["06"], vote20=ctx.vote["20"])
        print(f"  {nm}: {len(idx)} sampled faces, {len(y)} rows, {time.time() - t0:.0f} s", flush=True)
        del ctx, X, y, z, V, F
        import gc
        gc.collect()


def load_ctx(work, nm, rows_only=False, light=False):
    """rebuild a Ctx from disk (no recompute); light = no face adjacency (argmax-only evaluation, less RAM)."""
    z = np.load(Path(work) / "ctx" / f"{nm}.npz")
    if rows_only:
        return z["X"], z["y"], z["face"]
    c = np.load(Path(work) / "cache" / f"{nm}.npz")
    ctx = CM.Ctx.__new__(CM.Ctx)
    ctx.M = CM.FT.Mesh(c["v"].astype(np.float64), c["f"].astype(np.int64), adj=not light)
    ctx.G = z["G"]; ctx.lab = z["lab"].astype(np.float64); ctx.proto = z["proto"]; ctx.pal = z["pal"]
    ctx.share = z["share"]; ctx.vote = {"06": z["vote06"], "20": z["vote20"]}
    ctx.K = len(ctx.pal); ctx.luma = 0.5
    ctx.allowed_l = [int(k) for k in z["allowed"]] if "allowed" in z.files else list(range(ctx.K))
    ctx.style = CM.STYLES.get(json.loads((Path(work) / "cache" / f"{nm}.json").read_text()).get("style", "pixar"), 0)
    return ctx, c["l"].astype(np.int64), c["ignore"], c["protect"]


# figurines whose approved colours are an owner REMAP of the art (not readable from the texture) are evaluated but
# never trained on: teal bust = teal shirt in the art, owner chose Army Green (JOB.yaml 2026-12-03).  With it in
# training the saree hold-out fell to 64.7 % of area (dark green -> white); without it 89.1 % (2026-12-14).
TRAIN_EXCLUDE_GROUPS = {"teal"}


def train(work, names, weights_by_group=True, rounds=ROUNDS, extra=None, extra_names=None):
    import lightgbm as lgb
    Xs, ys, ws = [], [], []
    groups = {nm: json.loads((Path(work) / "cache" / f"{nm}.json").read_text())["group"] for nm in names}
    names = [nm for nm in names if groups[nm] not in TRAIN_EXCLUDE_GROUPS]
    groups = {nm: groups[nm] for nm in names}
    gcount = {}
    for nm in names:
        gcount[groups[nm]] = gcount.get(groups[nm], 0) + 1
    for nm in names:
        X, y, _ = load_ctx(work, nm, rows_only=True)
        if X.shape[1] == len(CM.FEAT_NAMES) - 1:          # rows built before the style column: append it
            st = CM.STYLES.get(json.loads((Path(work) / "cache" / f"{nm}.json").read_text()).get("style", "pixar"), 0)
            X = np.c_[X, np.full(len(X), st, np.float32)]
        if extra is not None:
            X = np.c_[X, extra(nm, X)]
        Xs.append(X); ys.append(y)
        ws.append(np.full(len(y), 1.0 / (gcount[groups[nm]] * len(y)) * 1e6, np.float32))   # each figurine counts once
    X = np.concatenate(Xs); y = np.concatenate(ys); w = np.concatenate(ws)
    import os
    drop = [c for c in os.environ.get("ML_DROP", "").split(",") if c]
    if drop:                                              # ablation: the column exists but is all-NaN -> never split on
        X[:, [CM.FEAT_NAMES.index(c) for c in drop]] = np.nan
    ds = lgb.Dataset(X, y, weight=w, feature_name=CM.FEAT_NAMES + list(extra_names or []), free_raw_data=True)
    t0 = time.time()
    b = lgb.train(PARAMS, ds, num_boost_round=rounds)
    print(f"    trained on {len(names)} models, {len(y)} rows, {time.time() - t0:.0f} s", flush=True)
    return b


def label_with(ctx, U, lam=5.0, speck=0.3, max_faces=2_500_000, margin=2.0):
    """graph cut (today's pairwise); meshes above max_faces are cut in x slabs (+ margin mm, core kept) for RAM."""
    import auto_colour as AC
    M = ctx.M
    n = M.n; K = ctx.K
    al = list(getattr(ctx, "allowed_l", range(K)))
    if n > max_faces:
        x = M.cent[:, 0]
        ns = int(np.ceil(n / (0.8 * max_faces)))
        edges = np.quantile(x, np.linspace(0, 1, ns + 1))
        out = U.argmin(1)
        for i in range(ns):
            core = (x >= edges[i]) & (x <= edges[i + 1])
            sel = np.flatnonzero((x >= edges[i] - margin) & (x <= edges[i + 1] + margin))
            vi, Fs = np.unique(M.F[sel], return_inverse=True)
            sub = type("C", (), {})()
            sub.M = CM.FT.Mesh(M.V[vi], Fs.reshape(-1, 3)); sub.K = K; sub.allowed_l = al
            ls = label_with(sub, U[sel], lam, speck, max_faces=10 ** 12)
            keep = core[sel]
            out[sel[keep]] = ls[keep]
            del sub
        return out
    allowed = np.zeros((n, K), bool); allowed[:, al] = True
    U = np.where(allowed, U, 1e9)
    w = AC.crease_weights(M.V, M.normal, M.cent, M.fa, M.fb, M.ev, lam)
    lab_ = AC.expand(U, w, M.fa, M.fb, allowed, al, 4, log=lambda m: None)
    return AC.merge_specks(lab_, M.area, M.fa, M.fb, M.EL, K, allowed, speck)


def baseline_U(ctx):
    """today's auto_colour unary (learnt prototype or palette colour, nearest), job colours only."""
    U = np.full((ctx.M.n, ctx.K), 1e9)
    for k in ctx.allowed_l:
        U[:, k] = np.minimum(ctx._d(ctx.lab, ctx.proto[k]), ctx._d(ctx.lab, ctx.pal[k]))
    return U


def cmd_lofo(work, groups_sel=None, scales=(10.0,), curve=False, out=None, rounds=ROUNDS, seeds=1):
    work = Path(work)
    names = sorted(p.stem for p in (work / "ctx").glob("*.npz"))
    grp = {nm: json.loads((work / "cache" / f"{nm}.json").read_text())["group"] for nm in names}
    G = sorted(set(grp.values()))
    res = []
    for g in (groups_sel or G):
        test = [nm for nm in names if grp[nm] == g]
        others = [h for h in G if h != g]
        sizes = [len(others)] if not curve else sorted(set([1, 2, 3, 4, len(others)] if len(others) >= 4 else [1, len(others)]))
        for ntr in sizes:
            for sd in range(seeds if ntr < len(others) else 1):
                rng = np.random.default_rng(sd + 17 * ntr)
                pick = list(rng.choice(others, ntr, replace=False)) if ntr < len(others) else others
                trn = [nm for nm in names if grp[nm] in pick]
                print(f"== hold out {g} ({test}); train on {sorted(pick)}", flush=True)
                b = train(work, trn, rounds=rounds)
                if ntr == len(others):                     # the hold-out model of this figurine (fault-ranker features)
                    (work / "lofo_models").mkdir(exist_ok=True)
                    b.save_model(str(work / "lofo_models" / f"colour_{g}.txt"))
                for nm in test:
                    wait_ram()
                    t0 = time.time()
                    ctx, L, ign, prot = load_ctx(work, nm)
                    valid = ~ign
                    P = CM.predict_ctx(b, ctx)
                    tp = time.time() - t0
                    row = dict(test=nm, group=g, train_groups=sorted(pick), n_train=ntr, seed=sd, faces=ctx.M.n)
                    row["ml_argmax"] = CM.evaluate(ctx.M, L, P.argmax(1), valid, prot)
                    if not curve or ntr == len(others):
                        Ub = baseline_U(ctx)
                        row["base_argmin"] = CM.evaluate(ctx.M, L, Ub.argmin(1), valid, prot)
                        t1 = time.time()
                        row["base_cut"] = CM.evaluate(ctx.M, L, label_with(ctx, Ub * ctx.M.area[:, None]), valid, prot)
                        row["t_base_cut"] = round(time.time() - t1, 1)
                    for sc in scales:
                        t1 = time.time()
                        lp = label_with(ctx, CM.unary_from_proba(P, ctx.M.area, sc))
                        row[f"ml_cut_s{sc:g}"] = CM.evaluate(ctx.M, L, lp, valid, prot)
                        row[f"t_ml_cut_s{sc:g}"] = round(time.time() - t1 + tp, 1)
                    res.append(row)
                    print("   ", json.dumps({k: (round(v["acc"], 4) if isinstance(v, dict) else v) for k, v in row.items()
                                           if k not in ("train_groups",)}), flush=True)
                    del ctx, P
                    import gc
                    gc.collect()
                if out:
                    Path(out).write_text(json.dumps(res, indent=1))
    return res


def cmd_cut_eval(work, model_dir="lofo_models_all", names=None, scale=12.0, out=None):
    """full-mesh graph cut of the SAVED leave-one-figurine-out models (no retraining): ML cut vs today's cut (same
    crease pairwise, same job colour list), both scored with CM.evaluate (area accuracy, boundary distance, printable
    wrong islands).  One mesh in memory at a time."""
    import lightgbm as lgb
    work = Path(work); res = json.loads(Path(out).read_text()) if out and Path(out).exists() else []
    done = {r["test"] for r in res}
    names = names or sorted(p.stem for p in (work / "ctx").glob("*.npz"))
    for nm in names:
        g = json.loads((work / "cache" / f"{nm}.json").read_text())["group"]
        mp = work / model_dir / f"colour_{g}.txt"
        if nm in done or not mp.exists():
            continue
        wait_ram()
        b = lgb.Booster(model_file=str(mp))
        t0 = time.time()
        ctx, L, ign, prot = load_ctx(work, nm)
        valid = ~ign
        t_load = time.time() - t0; t0 = time.time()
        P = CM.predict_ctx(b, ctx); tp = time.time() - t0
        row = dict(test=nm, group=g, model_dir=model_dir, faces=ctx.M.n, t_load=round(t_load, 1))
        Ub = baseline_U(ctx)
        row["base_argmin"] = CM.evaluate(ctx.M, L, Ub.argmin(1), valid, prot)
        row["ml_argmax"] = CM.evaluate(ctx.M, L, P.argmax(1), valid, prot)
        t1 = time.time()
        row["base_cut"] = CM.evaluate(ctx.M, L, label_with(ctx, Ub * ctx.M.area[:, None]), valid, prot)
        row["t_base_cut"] = round(time.time() - t1, 1)
        t1 = time.time()
        row["ml_cut"] = CM.evaluate(ctx.M, L, label_with(ctx, CM.unary_from_proba(P, ctx.M.area, scale)), valid, prot)
        row["t_ml_cut"] = round(time.time() - t1 + tp, 1)
        res.append(row)
        print(f"  {nm:12s} acc cut ML {row['ml_cut']['acc']:.4f} today {row['base_cut']['acc']:.4f} | bd p95 "
              f"{row['ml_cut']['bd_pred_p95']:.2f} vs {row['base_cut']['bd_pred_p95']:.2f} mm | printable wrong regions "
              f"{row['ml_cut']['wrong_regions_print']} vs {row['base_cut']['wrong_regions_print']} | t {row['t_ml_cut']} vs "
              f"{row['t_base_cut']} s", flush=True)
        if out:
            Path(out).write_text(json.dumps(res, indent=1, default=float))
        del ctx, P, Ub
        import gc; gc.collect()
    return res


# ------------------------------------------------------------------------------------------------ fault ranker data
WCD = "C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/wc"
FAULT_SRC = [   # (id, group, model, truth-after, texture cache name for nearest-centroid frgb transfer, extra args)
    ("saree_groom_owner", "saree", "projects/couple_green_saree/color_v8/ready/strong_d/groom.npz", f"{WCD}/groom_owner_after.npz",
     "saree_groom", []),
    ("saree_bride_cv1", "saree", "projects/couple_green_saree/color_v8/ready/final/bride_cv1.npz",
     "projects/couple_green_saree/color_v8/ready/cleanb/f9j.npz", "saree_bride", []),
    ("saree_bride_r1j", "saree", "projects/couple_green_saree/color_r1j/ready/final/bride.npz",
     "projects/couple_green_saree/color_r1k/work/bride_k3.npz", None, []),
    ("saint_r1", "saint", f"{WCD}/saint_r1_saint.npz", f"{WCD}/copy_r2final_saint.npz", None, []),
    ("serpent_r1", "saint", f"{WCD}/saint_r1_serpent.npz", f"{WCD}/copy_r2final_serpent.npz", None, []),
    ("mala_r1c", "mala", "projects/seated_sweatshirt_mala/color_r1c/final_r1c.npz",
     "projects/seated_sweatshirt_mala/color_r1d/final_r1d.npz", "mala", []),
    ("fds_r1", "football", "projects/football_dad_son/color_r1/final/football_dad_son.npz",
     "projects/football_dad_son/color_r1b/work/hl7.npz", "football", []),
    ("fds_t12", "football", "projects/football_dad_son/color_r1b/work/t12.npz", "projects/football_dad_son/color_r1b/work/t13.npz",
     "football", []),
    ("fds_t13", "football", "projects/football_dad_son/color_r1b/work/t13.npz", "projects/football_dad_son/color_r1b/work/t14.npz",
     "football", []),
]
for _r, _a, _b in (("r5e", "color/parts130_r5e", "color/parts130_r5m"), ("r5s", "color/parts130_r5s", "color/parts130_r5u"),
                   ("r6", "color_r6/out", "color_r7/out"), ("r7", "color_r7/out", "color_r8/out")):   # 4 of 6 (time box)
    for _p in ("groom", "bride"):
        FAULT_SRC.append((f"cgs_{_r}_{_p}", "cgs", f"projects/couple_gown_sherwani/{_a}/{_p}.npz",
                          f"projects/couple_gown_sherwani/{_b}/{_p}.npz", f"cgs_{_p}", []))
_E = "projects/anime_elf_staff/work/"
for _a, _b in (("a10", "a11"), ("a11", "a12"), ("a12", "a13"), ("a13", "a14"), ("a14", "a15"), ("a15", "a16"),
               ("a16", "a16d"), ("a16d", "a17f"), ("a17f", "a18h"), ("a18h", "a18l")):
    FAULT_SRC.append((f"elf_{_a}", "elf", f"{_E}figure_{_a}.npz", f"{_E}figure_{_b}.npz", "rgb", []))
FAULT_SRC.append(("elf_a18l", "elf", f"{_E}figure_a18l.npz", f"{_E}Figure_e4.npz", "rgb", []))   # owner lower-lash circle
# elf rounds a10-a17f use the JOB's 6 slots (3 = the silver slot painted gold, 4 = gold unused, 5 = red gems)
FAULT_PAL = {"elf": "skin=#B79A77,black=#0E0E10,white=#FFFFFF,gold=#EFC13A,gold2=#EFC13A,red=#BB1D11", "saree": "projects/couple_green_saree/JOB.yaml", "mala": "projects/seated_sweatshirt_mala/JOB.yaml",
             "football": "projects/football_dad_son/JOB.yaml", "cgs": "projects/couple_gown_sherwani/JOB.yaml",
             "saint": f"{WCD}/saint_palette.json"}


def npz_rows(path, key="f"):
    import zipfile
    with zipfile.ZipFile(path) as zf, zf.open(key + ".npy") as fh:
        ver = np.lib.format.read_magic(fh)
        sh = (np.lib.format.read_array_header_1_0(fh) if ver == (1, 0) else np.lib.format.read_array_header_2_0(fh))[0]
    return sh[0]


def cmd_fault_data(work, ids=None, par=1, max_faces=None):
    par = int(__import__("os").environ.get("ML_PAR", par))
    """run wrong_colour.py --ml-dump on every rejected -> fixed pair (texture transferred from the registry cache),
    with the colour model that never saw that figurine (lofo_models/colour_<group>.txt)."""
    import subprocess
    from scipy.spatial import cKDTree
    work = Path(work); (work / "fault_in").mkdir(exist_ok=True); (work / "fault").mkdir(exist_ok=True)
    py = sys.executable
    jobs = []
    for fid, g, model, after, texc, extra in FAULT_SRC:
        if ids and fid not in ids:
            continue
        dump = work / "fault" / f"{fid}.npz"
        if dump.exists():
            continue
        m = ROOT / model if not model.startswith("C:") else Path(model)
        if max_faces and npz_rows(m) > max_faces:
            print(f"  {fid}: {npz_rows(m)} faces > {max_faces}, later", flush=True); continue
        if texc == "rgb":                                 # the round carries its own per-face texture
            mi = work / "fault_in" / f"{fid}.npz"
            if not mi.exists():
                wait_ram()
                z = dict(np.load(m)); z["frgb"] = z.pop("rgb")
                np.savez(mi, **z); del z
            m = mi
        elif texc:
            mi = work / "fault_in" / f"{fid}.npz"
            if not mi.exists():
                z = dict(np.load(m)); c = np.load(work / "cache" / f"{texc}.npz")
                C = z["v"].astype(np.float64)[z["f"].astype(np.int64)].mean(1)
                Cc = c["v"].astype(np.float64)[c["f"].astype(np.int64)].mean(1)
                d, j = cKDTree(Cc).query(C, workers=-1)
                print(f"  {fid}: frgb from {texc}, median {np.median(d):.4f} mm, p95 {np.percentile(d, 95):.3f}", flush=True)
                if np.median(d) > 0.05:
                    print(f"  {fid}: frames differ -> no texture", flush=True); mi = m
                else:
                    z["frgb"] = c["frgb"][j]
                    np.savez(mi, **z)
            m = mi
        pal = FAULT_PAL[g]
        cm = work / "lofo_models" / f"colour_{g}.txt"
        if not cm.exists():
            cm = work / "lofo_models_all" / f"colour_{g}.txt"
        cmd = [py, str(ROOT / "scripts/qa/wrong_colour.py"), str(m), str(work / "fault" / fid), "--no-sheet",
               "--truth-after", str(ROOT / after if not after.startswith("C:") else after), "--ml-dump", str(dump)]
        cmd += ["--job", str(ROOT / pal)] if pal.endswith(".yaml") else ["--palette", pal]
        cmd += ["--ml-style", {"elf": "anime", "saint": "statue", "saree": "semi_real", "football": "semi_real",
                               "mala": "semi_real"}.get(g, "pixar")]
        if cm.exists():
            cmd += ["--ml-colour", str(cm)]
        jobs.append((fid, cmd + extra))
    # the elf first (owner: "Why not elf for training?"), its owner-circle pair a18l -> e4 before the rest
    jobs.sort(key=lambda j: 0 if j[0] == "elf_a18l" else 1 if j[0].startswith("elf") else 2)
    running = []
    for fid, cmd in jobs:
        wait_ram()
        while len(running) >= par:
            for r in running[:]:
                if r[1].poll() is not None:
                    running.remove(r); print(f"  done {r[0]} rc {r[1].returncode}", flush=True)
            time.sleep(2)
        log = open(work / "fault" / f"{fid}.log", "w")
        print(f"  start {fid}", flush=True)
        running.append((fid, subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=str(ROOT))))
    for r in running:
        r[1].wait(); print(f"  done {r[0]} rc {r[1].returncode}", flush=True)


FAULT_EXCLUDE = {"saint_r1": [(-4.32, -5.2, 117.97, 3.5), (4.76, -5.28, 118.0, 3.5)]}   # owner REJECTED the r2 eyes
FPARAMS = dict(objective="binary", learning_rate=0.05, num_leaves=15, min_data_in_leaf=20, feature_fraction=0.8,
               bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, num_threads=NJ, verbose=-1, seed=0)
FROUNDS = 200


def load_fault(work):
    from ml import fault_ranker as FR
    grp = {fid: g for fid, g, *_ in FAULT_SRC}
    D = {}
    for p in sorted((Path(work) / "fault").glob("*.npz")):
        z = np.load(p)
        regs = json.loads(str(z["regs"])); truth = json.loads(str(z["truth"]))
        keep = np.ones(len(z["y"]), bool)
        ex = FAULT_EXCLUDE.get(p.stem, [])
        for x, y, zz, r in ex:
            keep &= np.linalg.norm(z["at"] - [x, y, zz], axis=1) > r
            truth = [t for t in truth if np.linalg.norm(np.asarray(t["at"]) - [x, y, zz]) > r]
        tid = {t["id"] for t in truth}
        regs = [[r for r in rr if r in tid] for rr, k in zip(regs, keep) if k]
        D[p.stem] = dict(group=grp.get(p.stem, "?"), X=z["X"][keep], y=np.array([bool(r) for r in regs]),
                         gate=z["gate"][keep], printable=z["printable"][keep], regs=regs, truth=truth,
                         check=z["check"][keep], order=np.arange(int(keep.sum())), at=z["at"][keep])
        assert D[p.stem]["X"].shape[1] == len(FR.NAMES), (p, D[p.stem]["X"].shape)
    return D


_CG = "projects/couple_gown_sherwani/color_r8/circles_all.json"; _CF = "projects/football_dad_son/circles.json"
FAULT_CIRCLES = {"cgs_r5e": (_CG, ["r5.G", "r5.B"]), "cgs_r5s": (_CG, ["r5.S"]), "cgs_r6": (_CG, ["r7-"]),
                 "cgs_r7": (_CG, ["r8."]),
                 "fds_r1": (_CF, ["r1-dad", "r1b-dad-goatee", "r1b-boy-teeth", "r1b-boy-mouth-inside", "r1b-boy-fringe"]),
                 "fds_t12": (_CF, ["r1b-boy-mouth-inner-skin"]), "fds_t13": (_CF, ["r1b-boy-crown", "r1b-boy-gum"]),
                 "saint_r1": (WCD + "/saint_circles.json", ["lap", "hood"])}


def circles_for(fid):
    for k, (f, pre) in FAULT_CIRCLES.items():
        if fid == k or fid.startswith(k + "_"):
            p = Path(f) if f.startswith("C:") else ROOT / f
            d = json.loads(p.read_text())
            fx = d.get("fixtures", d) if isinstance(d, dict) else d
            part = fid[len(k) + 1:] if fid != k else None
            out = []
            for c in fx:
                nm = c.get("id", c.get("name", ""))
                if any(nm.startswith(x) for x in pre) and (part is None or c.get("part", part) == part):
                    out.append((nm, np.asarray(c["at"], float), float(c.get("radius", 1.5))))
            return out
    return []


def circle_metrics(at, circ, order, gate_mask):
    out = {}
    for name, sel in (("top10", order[:10]), ("top20", order[:20]), ("gate", np.flatnonzero(gate_mask))):
        n = 0
        for _, c, r in circ:
            if len(sel) and (np.linalg.norm(at[sel] - c, axis=1) <= max(1.5, r)).any():
                n += 1
        out[f"circ_{name}"] = n
    out["circles"] = len(circ)
    return out


def rank_metrics(d, order, gate_mask, tmin=0.25):
    """recall of truth regions (>= tmin mm2) by the top 10 / 20 / gate findings, and precision (findings on truth)."""
    big = {t["id"]: t["mm2"] for t in d["truth"] if t["mm2"] >= tmin}
    R = len(big); A = sum(big.values())
    out = dict(regions=R, findings=len(order))
    for name, sel in (("top10", order[:10]), ("top20", order[:20]), ("gate", np.flatnonzero(gate_mask))):
        hit = set()
        for i in sel:
            hit |= {r for r in d["regs"][i] if r in big}
        out[f"rec_{name}"] = len(hit) / max(R, 1)
        out[f"rec_{name}_area"] = sum(big[r] for r in hit) / max(A, 1e-9)
        out[f"prec_{name}"] = float(np.mean([bool(d["regs"][i]) for i in sel])) if len(sel) else float("nan")
        out[f"n_{name}"] = len(sel)
    return out


def cmd_lofo_fault(work, out=None):
    import lightgbm as lgb
    from ml import fault_ranker as FR
    D = load_fault(work)
    G = sorted({d["group"] for d in D.values()})
    rows = []
    for g in G:
        tr = [k for k, d in D.items() if d["group"] != g]; te = [k for k, d in D.items() if d["group"] == g]
        X = np.concatenate([D[k]["X"] for k in tr]); y = np.concatenate([D[k]["y"] for k in tr])
        # each training model counts equally (cgs has 12 rounds, saint 2)
        w = np.concatenate([np.full(len(D[k]["y"]), 1.0 / len(D[k]["y"])) for k in tr]) * len(y)
        pos = max(y.mean(), 1e-3)
        b = lgb.train(dict(FPARAMS, scale_pos_weight=float((1 - pos) / pos)), lgb.Dataset(X, y.astype(int), weight=w,
                      feature_name=FR.NAMES), FROUNDS)
        # threshold from the TRAINING models: the score where training precision reaches 0.5 (else the F1 best)
        s_tr = b.predict(X)
        thr = 0.5
        best = -1
        for t in np.quantile(s_tr, np.linspace(0.5, 0.995, 120)):
            m = s_tr >= t
            if m.sum() < 5:
                continue
            pr = y[m].mean(); rc = (m & y).sum() / max(y.sum(), 1); f1 = 2 * pr * rc / max(pr + rc, 1e-9)
            if f1 > best:
                best, thr = f1, float(t)
        for k in te:
            d = D[k]
            s = b.predict(d["X"])
            base = rank_metrics(d, d["order"], d["gate"])
            mlr = rank_metrics(d, np.argsort(-s), s >= thr)
            nb = int(d["gate"].sum())                          # same budget: ML's top-N, N = today's gate size
            same = np.zeros(len(s), bool); same[np.argsort(-s)[:nb]] = True
            mls = rank_metrics(d, np.argsort(-s), same)
            from sklearn.metrics import roc_auc_score
            auc = roc_auc_score(d["y"], s) if 0 < d["y"].sum() < len(d["y"]) else float("nan")
            auc_b = roc_auc_score(d["y"], -d["order"]) if 0 < d["y"].sum() < len(d["y"]) else float("nan")
            circ = circles_for(k)
            if circ:
                base.update(circle_metrics(d["at"], circ, d["order"], d["gate"]))
                mlr.update(circle_metrics(d["at"], circ, np.argsort(-s), s >= thr))
                mls.update(circle_metrics(d["at"], circ, np.argsort(-s), same))
            rows.append(dict(model=k, group=g, thr=round(thr, 3), auc_ml=auc, auc_base=auc_b, base=base, ml=mlr,
                             ml_same_budget=mls))
            print(f"{k:20s} {g:8s} R={base['regions']:3d} n={base['findings']:4d} | top10 {base['rec_top10']:.2f}->{mlr['rec_top10']:.2f} "
                  f"top20 {base['rec_top20']:.2f}->{mlr['rec_top20']:.2f} | gate rec {base['rec_gate']:.2f} ({base['n_gate']}, prec "
                  f"{base['prec_gate']:.2f}) -> {mlr['rec_gate']:.2f} ({mlr['n_gate']}, prec {mlr['prec_gate']:.2f}) | AUC "
                  f"{auc_b:.2f}->{auc:.2f}", flush=True)
    if out:
        Path(out).write_text(json.dumps(rows, indent=1, default=float))
    return rows


def cmd_fit_fault(work):
    import lightgbm as lgb
    from ml import fault_ranker as FR
    D = load_fault(work)
    X = np.concatenate([d["X"] for d in D.values()]); y = np.concatenate([d["y"] for d in D.values()])
    w = np.concatenate([np.full(len(d["y"]), 1.0 / len(d["y"])) for d in D.values()]) * len(y)
    pos = max(y.mean(), 1e-3)
    b = lgb.train(dict(FPARAMS, scale_pos_weight=float((1 - pos) / pos)), lgb.Dataset(X, y.astype(int), weight=w,
                  feature_name=FR.NAMES), FROUNDS)
    s = b.predict(X); thr = 0.5; best = -1
    for t in np.quantile(s, np.linspace(0.5, 0.995, 120)):
        m = s >= t
        if m.sum() < 5:
            continue
        pr = y[m].mean(); rc = (m & y).sum() / max(y.sum(), 1); f1 = 2 * pr * rc / max(pr + rc, 1e-9)
        if f1 > best:
            best, thr = f1, float(t)
    FR.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    p = FR.MODEL_DIR / "fault_lgbm.txt"
    b.save_model(str(p))
    p.with_suffix(".json").write_text(json.dumps(dict(trained_on=sorted(D), threshold=thr, features=FR.NAMES, params=FPARAMS,
                                                      rounds=FROUNDS, built=time.strftime("%Y-%m-%d %H:%M")), indent=1))
    print("wrote", p, "threshold", round(thr, 3))


def cmd_curve(work, sizes=(1, 3, 6), seeds=1, skip=("family",), out=None, step=5, only=None, save_full=False,
              exclude=(), save_dir="lofo_models_all"):
    """learning curve: hold out one figurine, train on n random OTHER figurines, area accuracy of the per-face argmax on
    every `step`-th face of the held-out models (unbiased by area weighting; no graph cut: it is the unary we compare)."""
    work = Path(work)
    names = sorted(p.stem for p in (work / "ctx").glob("*.npz"))
    grp = {nm: json.loads((work / "cache" / f"{nm}.json").read_text())["group"] for nm in names}
    names = [nm for nm in names if grp[nm] not in exclude]
    G = sorted(set(grp[nm] for nm in names))
    res = []
    for g in G:
        if g in skip or (only and g not in only):
            continue
        test = [nm for nm in names if grp[nm] == g]
        others = [h for h in G if h != g]
        for ntr in (sizes if not save_full else [len(others)]):
            if ntr > len(others) or (ntr == len(others) and not save_full):
                continue
            for sd in range(seeds):
                pick = sorted(np.random.default_rng(100 + sd + 7 * ntr + 31 * G.index(g)).choice(others, ntr, replace=False))
                b = train(work, [nm for nm in names if grp[nm] in pick])
                if save_full and save_dir:
                    (work / save_dir).mkdir(exist_ok=True)
                    b.save_model(str(work / save_dir / f"colour_{g}.txt"))
                for nm in test:
                    wait_ram()
                    ctx, L, ign, prot = load_ctx(work, nm, light=True)
                    idx = np.arange(0, ctx.M.n, step)
                    X, _, _ = ctx.rows(idx)
                    Pa = CM.softmax_rows(b.predict(X, raw_score=True, num_threads=NJ), len(idx), len(ctx.allowed_l))
                    P = np.zeros((len(idx), ctx.K)); P[:, ctx.allowed_l] = Pa
                    A = ctx.M.area[idx]; v = ~ign[idx]
                    acc = float(A[v & (P.argmax(1) == L[idx])].sum() / A[v].sum())
                    Ub = baseline_U(ctx)[idx] if save_full else None
                    acc_b = float(A[v & (Ub.argmin(1) == L[idx])].sum() / A[v].sum()) if Ub is not None else None
                    res.append(dict(test=nm, group=g, n_train=ntr, seed=sd, train_groups=list(map(str, pick)), acc=acc,
                                    acc_base_argmin=acc_b))
                    print(f"  curve {nm:12s} n_train {ntr} seed {sd} {pick}: acc {acc:.4f}", flush=True)
                    del ctx, X, P
                    import gc
                    gc.collect()
                if out:
                    Path(out).write_text(json.dumps(res, indent=1))
    return res


def table_eval(work, nm, b, extra=None):
    """LIGHT evaluation on the cached 60 k sampled faces of one model (no mesh load): ML argmax vs today's unary
    argmin, by face count and by face area (the sample is half area-weighted, half within 1 mm of a boundary)."""
    z = np.load(Path(work) / "ctx" / f"{nm}.npz")
    X, y = z["X"], z["y"]
    Ka = len(z["allowed"])
    if X.shape[1] == len(CM.FEAT_NAMES) - 1:
        st = CM.STYLES.get(json.loads((Path(work) / "cache" / f"{nm}.json").read_text()).get("style", "pixar"), 0)
        X = np.c_[X, np.full(len(X), st, np.float32)]
    if extra is not None:
        X = np.c_[X, extra(nm, X)]
    m = len(y) // Ka
    Y = y.reshape(m, Ka)
    s_ml = b.predict(X, raw_score=True, num_threads=NJ).reshape(m, Ka)
    dpr = X[:, CM.FEAT_NAMES.index("d_proto")].reshape(m, Ka); dpa = X[:, CM.FEAT_NAMES.index("d_pal")].reshape(m, Ka)
    ok_ml = Y[np.arange(m), s_ml.argmax(1)] == 1
    ok_b = Y[np.arange(m), np.minimum(dpr, dpa).argmin(1)] == 1
    A = np.exp(X[::Ka, CM.FEAT_NAMES.index("logarea")].astype(np.float64))
    return dict(faces=m, ml=float(ok_ml.mean()), base=float(ok_b.mean()),
                ml_area=float(A[ok_ml].sum() / A.sum()), base_area=float(A[ok_b].sum() / A.sum()))


def cmd_lofo_table(work, out=None, exclude=(), sizes=None, seeds=1, only=None, rounds=ROUNDS, tag="", extra=None,
                   extra_names=None, save_dir=None):
    """leave-one-figurine-out on the cached tables only (RAM-light: the owner's 2-heavy-jobs rule)."""
    work = Path(work)
    names = sorted(p.stem for p in (work / "ctx").glob("*.npz"))
    grp = {nm: json.loads((work / "cache" / f"{nm}.json").read_text())["group"] for nm in names}
    names = [nm for nm in names if grp[nm] not in exclude]
    G = sorted(set(grp[nm] for nm in names))
    res = []
    for g in G:
        if only and g not in only:
            continue
        others = [h for h in G if h != g and h not in TRAIN_EXCLUDE_GROUPS]
        for ntr in (sizes or [len(others)]):
            if ntr > len(others):
                continue
            for sd in range(seeds if ntr < len(others) else 1):
                pick = sorted(np.random.default_rng(100 + sd + 7 * ntr + 31 * G.index(g)).choice(others, ntr, replace=False)) \
                    if ntr < len(others) else others
                wait_ram(3.5)                                  # other sessions share the PC
                t0 = time.time()
                b = train(work, [nm for nm in names if grp[nm] in pick], rounds=rounds, extra=extra, extra_names=extra_names)
                t_train = round(time.time() - t0, 1)
                if save_dir and ntr == len(others):            # the full-size LOFO model: the fault step uses it
                    (work / save_dir).mkdir(exist_ok=True)
                    b.save_model(str(work / save_dir / f"colour_{g}.txt"))
                for nm in [nm for nm in names if grp[nm] == g]:
                    r = table_eval(work, nm, b, extra)
                    r.update(test=nm, group=g, n_train=ntr, seed=sd, train_groups=list(map(str, pick)), tag=tag,
                             t_train=t_train)
                    res.append(r)
                    print(f"  {tag:8s} {nm:12s} n_train {ntr} seed {sd}: ML {r['ml']:.4f} (area {r['ml_area']:.4f})  "
                          f"today {r['base']:.4f} (area {r['base_area']:.4f})", flush=True)
                if out:
                    Path(out).write_text(json.dumps(res, indent=1))
    return res


# Codex's per-face 3D features (PointNet++ 32 PCA columns, float16, one row per face of the SAME mesh): data only,
# their code is not used.  Matched by face count + an alignment check (cx_align).
CODEX_F3D = Path(r"C:\Users\tejas\Documents\codex 3d model color\real_truth\features3d")
CODEX_MAP = {"cgs_bride": "owner_circles/couple_gown_sherwani/color_r8/out/bride.npz",
             "cgs_groom": "owner_circles/couple_gown_sherwani/color_r8/out/groom.npz",
             "family": "owner_circles/family_70th_birthday/final_r15_whole.npz",
             "football": "owner_circles/football_dad_son/color_r1b/work/t14.npz",
             "mala": "owner_circles/seated_sweatshirt_mala/color_r1g/final_r1i.npz",
             "saree_bride": "bride_clean_round/after.npz", "saree_groom": "groom_owner_repaint/ours_before.npz",
             "saint": "saint_circles/saint_r1.npz", "serpent": "saint_circles/serpent_r1.npz"}


def read_rows_npz(path, key, rows, chunk=262144):
    """rows of an UNCOMPRESSED npz member without loading the whole array (RAM rule)."""
    import zipfile
    rows = np.asarray(rows)
    with zipfile.ZipFile(path) as zf:
        with zf.open(key + ".npy") as fh:
            ver = np.lib.format.read_magic(fh)
            sh, fo, dt = (np.lib.format.read_array_header_1_0(fh) if ver == (1, 0)
                          else np.lib.format.read_array_header_2_0(fh))
            ncol = int(np.prod(sh[1:])); rb = ncol * dt.itemsize
            out = np.zeros((len(rows), ncol), dt)
            order = np.argsort(rows); rs = rows[order]
            start = 0
            while start < sh[0]:
                n = min(chunk, sh[0] - start)
                buf = np.frombuffer(fh.read(n * rb), dt).reshape(n, ncol)
                a, b = np.searchsorted(rs, [start, start + n])
                out[order[a:b]] = buf[rs[a:b] - start]
                start += n
    return out, sh


def cmd_codex_cols(work):
    """per sampled face of each ctx table: Codex's 32 feature columns -> WORK/cx/<name>.npz (face, feat)."""
    work = Path(work); (work / "cx").mkdir(exist_ok=True)
    rep = {}
    for nm, rel in CODEX_MAP.items():
        f = CODEX_F3D / rel
        c = work / "ctx" / f"{nm}.npz"
        if not f.exists() or not c.exists():
            continue
        z = np.load(c)
        faces = np.unique(z["face"])
        n_cache = json.loads((work / "cache" / f"{nm}.json").read_text())["faces"]
        feat, sh = read_rows_npz(f, "feat", faces)
        if sh[0] != n_cache:
            print(f"{nm}: face count {sh[0]} != {n_cache}, skipped"); continue
        # alignment check: Codex features must predict this mesh's normal + height (linear R^2) on the sample
        G = z["G"][faces]
        tgt = G[:, [CM.FT.FACE_NAMES.index(k) for k in ("nx", "ny", "nz", "zrel")]].astype(np.float64)
        A = np.c_[feat.astype(np.float64), np.ones(len(faces))]
        rng = np.random.default_rng(0); perm = rng.permutation(len(faces))
        def r2(Af):
            co, *_ = np.linalg.lstsq(Af, tgt, rcond=None)
            return float(1 - ((Af @ co - tgt) ** 2).sum() / ((tgt - tgt.mean(0)) ** 2).sum())
        rep[nm] = dict(r2_aligned=round(r2(A), 3), r2_shuffled=round(r2(A[perm]), 3), faces=int(len(faces)))
        print(nm, rep[nm], flush=True)
        np.savez(work / "cx" / f"{nm}.npz", face=faces, feat=feat)
    (work / "cx" / "align.json").write_text(json.dumps(rep, indent=1))


def codex_extra(work):
    """extra-column function for train()/table_eval(): 32 Codex columns per row, NaN where a model has none."""
    work = Path(work); cache = {}
    def f(nm, X):
        if nm not in cache:
            p = work / "cx" / f"{nm}.npz"
            cache[nm] = np.load(p) if p.exists() else None
        z = np.load(work / "ctx" / f"{nm}.npz")["face"]
        out = np.full((len(z), 32), np.nan, np.float32)
        c = cache[nm]
        if c is not None:
            out[:] = c["feat"][np.searchsorted(c["face"], z)].astype(np.float32)
        return out
    return f


def cmd_eval_full(work, model_dir, out, names=None, step=5, cx=False, chunk=100_000):
    """MESH-FREE full evaluation of saved LOFO models: every `step`-th face of each held-out model, rows rebuilt from the
    cached per-face tables (G, lab, votes; read in row chunks) -> area accuracy of ML argmax vs today's unary argmin,
    overall and on designed (protect) faces.  No mesh load, so it respects the 2-heavy-jobs rule."""
    import lightgbm as lgb
    work = Path(work); res = []
    names = names or sorted(p.stem for p in (work / "ctx").glob("*.npz"))
    for nm in names:
        meta = json.loads((work / "cache" / f"{nm}.json").read_text()); g = meta["group"]
        mp = work / model_dir / f"colour_{g}.txt"
        if not mp.exists() or (cx and nm not in CODEX_MAP):
            continue
        t0 = time.time()
        b = lgb.Booster(model_file=str(mp))
        cz = np.load(work / "ctx" / f"{nm}.npz")
        n = meta["faces"]
        idx = np.arange(0, n, step)
        cp = work / "ctx" / f"{nm}.npz"; kp = work / "cache" / f"{nm}.npz"
        ctx = CM.Ctx.__new__(CM.Ctx)
        ctx.G = read_rows_npz(cp, "G", idx)[0]; ctx.lab = read_rows_npz(cp, "lab", idx)[0].astype(np.float64)
        ctx.vote = {"06": read_rows_npz(cp, "vote06", idx)[0], "20": read_rows_npz(cp, "vote20", idx)[0]}
        ctx.proto = cz["proto"]; ctx.pal = cz["pal"]; ctx.share = cz["share"]; ctx.K = len(ctx.pal); ctx.luma = 0.5
        ctx.allowed_l = [int(k) for k in cz["allowed"]]; ctx.style = CM.STYLES.get(meta.get("style", "pixar"), 0)
        L = read_rows_npz(kp, "l", idx)[0].ravel().astype(np.int64)
        ign = read_rows_npz(kp, "ignore", idx)[0].ravel().astype(bool)
        prot = read_rows_npz(kp, "protect", idx)[0].ravel().astype(bool)
        feat = read_rows_npz(CODEX_F3D / CODEX_MAP[nm], "feat", idx)[0] if cx else None
        al = np.array(ctx.allowed_l); Ka = len(al)
        p_ml = np.zeros(len(idx), np.int64); p_b = np.zeros(len(idx), np.int64)
        loc = np.arange(len(idx))
        for i in range(0, len(idx), chunk):
            j = loc[i:i + chunk]
            X, _, _ = ctx.rows(j)
            if b.num_feature() == X.shape[1] - 1:
                X = X[:, :-1]
            if feat is not None:
                X = np.c_[X, np.repeat(feat[j].astype(np.float32), Ka, axis=0)]
            s_ = b.predict(X, raw_score=True, num_threads=NJ).reshape(len(j), Ka)
            p_ml[j] = al[s_.argmax(1)]
            dpr = X[:, CM.FEAT_NAMES.index("d_proto")].reshape(len(j), Ka)
            dpa = X[:, CM.FEAT_NAMES.index("d_pal")].reshape(len(j), Ka)
            p_b[j] = al[np.minimum(dpr, dpa).argmin(1)]
            del X
        A = np.exp(ctx.G[:, CM.FT.FACE_NAMES.index("logarea")].astype(np.float64))
        v = ~ign
        def acc(p, m):
            m = m & v
            return float(A[m & (p == L)].sum() / max(A[m].sum(), 1e-12))
        r = dict(test=nm, group=g, model_dir=model_dir, step=step, faces=int(v.sum()),
                 ml=acc(p_ml, v), base=acc(p_b, v), ml_designed=acc(p_ml, prot), base_designed=acc(p_b, prot),
                 ml_undesigned=acc(p_ml, ~prot), base_undesigned=acc(p_b, ~prot),
                 designed_share=float(A[prot & v].sum() / A[v].sum()), t=round(time.time() - t0, 1))
        res.append(r)
        print(f"  {model_dir:18s} {nm:12s} area acc ML {r['ml']:.4f} today {r['base']:.4f} | designed {r['ml_designed']:.4f}"
              f" vs {r['base_designed']:.4f} ({r['designed_share']:.1%} of area) | {r['t']} s", flush=True)
        Path(out).write_text(json.dumps(res, indent=1))
        del ctx, cz
        import gc; gc.collect()
    return res


def cmd_fit(work, rounds=ROUNDS):
    work = Path(work)
    names = sorted(p.stem for p in (work / "ctx").glob("*.npz"))
    names = [nm for nm in names
             if json.loads((work / "cache" / f"{nm}.json").read_text())["group"] not in TRAIN_EXCLUDE_GROUPS]
    b = train(work, names, rounds=rounds)
    CM.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    p = CM.MODEL_DIR / "colour_lgbm.txt"
    b.save_model(str(p))
    grp = sorted({json.loads((work / "cache" / f"{nm}.json").read_text())["group"] for nm in names})
    p.with_suffix(".json").write_text(json.dumps(dict(trained_on=names, groups=grp, features=CM.FEAT_NAMES, params=PARAMS,
                                                      rounds=rounds, unary_scale=12.0,
                                                      built=time.strftime("%Y-%m-%d %H:%M")), indent=1))
    print("wrote", p)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd"); ap.add_argument("work"); ap.add_argument("names", nargs="*")
    ap.add_argument("--groups"); ap.add_argument("--scales", default="10")
    ap.add_argument("--curve", action="store_true"); ap.add_argument("--out"); ap.add_argument("--rounds", type=int, default=ROUNDS)
    ap.add_argument("--seeds", type=int, default=1); ap.add_argument("--max-faces", type=int)
    a = ap.parse_args()
    if a.cmd == "ctx":
        cmd_ctx(a.work, a.names)
    elif a.cmd == "lofo-colour":
        cmd_lofo(a.work, a.groups.split(",") if a.groups else None, [float(x) for x in a.scales.split(",")], a.curve,
                 a.out, a.rounds, a.seeds)
    elif a.cmd == "curve":
        cmd_curve(a.work, out=a.out, seeds=a.seeds, only=a.groups.split(",") if a.groups else None)
    elif a.cmd == "lofo-fast":                            # every figurine held out once, all others in training,
        cmd_curve(a.work, out=a.out, save_full=True, skip=())   # per-face argmax only; saves lofo_models_all/
    elif a.cmd == "lofo-table":                           # light: cached tables only, with and without the elf
        cmd_lofo_table(a.work, a.out, tag="all", save_dir="lofo_models_all")
    elif a.cmd == "lofo-table-noelf":
        cmd_lofo_table(a.work, a.out, exclude=("elf",), tag="noelf", save_dir="lofo_models_noelf")
    elif a.cmd == "curve-table":
        cmd_lofo_table(a.work, a.out, sizes=[1, 3, 6, 9], seeds=a.seeds, tag="curve",
                       only=a.groups.split(",") if a.groups else None)
    elif a.cmd == "eval-full":                            # mesh-free, every 5th face, saved LOFO models in --groups DIR
        cmd_eval_full(a.work, a.groups or "lofo_models_all", a.out, names=a.names or None,
                      cx=(a.groups or "").endswith("_cx"))
    elif a.cmd == "lofo-table-drop":                      # ML_DROP=col,col ML_SAVE=dir (ablation)
        import os
        cmd_lofo_table(a.work, a.out, tag="drop", save_dir=os.environ.get("ML_SAVE"),
                       only=a.groups.split(",") if a.groups else None)
    elif a.cmd == "cut-eval":                             # full-mesh graph cut of saved LOFO models (--groups DIR)
        cmd_cut_eval(a.work, a.groups or "lofo_models_all", a.names or None, out=a.out)
    elif a.cmd == "codex-cols":
        cmd_codex_cols(a.work)
    elif a.cmd in ("lofo-table-cx", "lofo-table-nocx"):     # the 9 models Codex has features for, with / without them
        cx = a.cmd.endswith("-cx")
        cmd_lofo_table(a.work, a.out, exclude=tuple(g for g in ("teal", "whitetee", "kylo", "elf")),
                       tag="cx" if cx else "nocx", extra=codex_extra(a.work) if cx else None,
                       save_dir="lofo_models_cx" if cx else "lofo_models_nocx",
                       extra_names=[f"cx{i}" for i in range(32)] if cx else None)
    elif a.cmd == "lofo-fast-noelf":                      # the same WITHOUT the elf (owner: does the elf help?)
        cmd_curve(a.work, out=a.out, save_full=True, skip=(), exclude=("elf",), save_dir=None)
    elif a.cmd == "lofo-fault":
        cmd_lofo_fault(a.work, a.out)
    elif a.cmd == "fit-fault":
        cmd_fit_fault(a.work)
    elif a.cmd == "fault-data":
        cmd_fault_data(a.work, a.names or None, max_faces=a.max_faces)
    elif a.cmd == "fit-colour":
        cmd_fit(a.work, a.rounds)
