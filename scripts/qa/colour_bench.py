"""colour_bench.py: run ANY colouring method on every accepted figurine and rank the methods.

Owner 2026-12-15: "use all our previous model to test score rank run experiments ... all should be scored".
The accepted figurines are the ML cache (scripts/ml/data.py: <name>.npz with v, f, l = accepted paint, frgb = texture,
ignore; <name>.json with names, hexes, group).  A METHOD is a command line that turns an input npz into a coloured
npz on the same faces.  The method never sees the accepted paint.  Score = scripts/qa/edge_score.py (edges and
regions, colour names ignored), whole model + face zone + body, plus the seconds it took.

  run    python scripts/qa/colour_bench.py run CACHE WORK NAME --cmd "python scripts/auto/auto_colour.py {inp} {out} --palette {palette}"
              [--from OTHER_METHOD] [--only fig1,fig2] [--skip family] [--force]
         {inp} = WORK/in/<fig>.npz (v, f, rgb: the texture; no labels), or with --from the OTHER method's output
         {out} = WORK/<NAME>/<fig>.npz     {palette} = "skin=#E6BAA8,black=#0E0E10,..."     {fig} = the figurine name
         {group} = its group (for leave-one-group-out models: --edge-model WORK/lofo/edge_{group}.txt)   {zone} = the face box
         One figurine at a time; waits while free RAM < 3 GB.
  table  python scripts/qa/colour_bench.py table WORK [--key F@0.2] [--part face] [--md OUT.md]
         one row per method: mean over the figurines every listed method has finished, + per-figurine columns.
  zones  WORK/zones.json holds the face-zone box per figurine (written on the first run; edit it to correct one).
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))


def free_gb():
    try:
        import psutil
        return psutil.virtual_memory().available / 2 ** 30
    except Exception:
        return 99.0


def wait_ram(gb=3.0):
    while free_gb() < gb:
        print(f"  free RAM {free_gb():.1f} GB < {gb}: waiting", flush=True); time.sleep(20)


def face_zone(V, F, L, names):
    """crude head box: around the small white pieces (eyes, teeth) in the upper 45 % of the figure."""
    cen = V[F].mean(1); H = V[:, 2].max() - V[:, 2].min()
    wi = names.index("white") if "white" in names else -1
    top = (L == wi) & (cen[:, 2] > V[:, 2].min() + 0.55 * H)
    c = np.median(cen[top], 0) if top.sum() > 50 else np.array([np.median(cen[:, 0]), np.median(cen[:, 1]), V[:, 2].max() - 0.15 * H])
    r = 0.13 * H
    return [float(x) for x in (c[0] - r, c[0] + r, V[:, 1].min(), c[1] + 0.06 * H, c[2] - r, c[2] + r)]


def figs(cache, only=None, skip=()):
    out = sorted(p.stem for p in Path(cache).glob("*.npz") if (Path(cache) / (p.stem + ".json")).exists())
    return [n for n in out if (not only or n in only) and n not in skip]


def cmd_run(a):
    import clay_parts as CP
    import edge_score as ES
    cache, work = Path(a.cache), Path(a.work)
    (work / "in").mkdir(parents=True, exist_ok=True); (work / a.name).mkdir(exist_ok=True)
    zp = work / "zones.json"
    zones = json.loads(zp.read_text()) if zp.exists() else {}
    (work / a.name / "cmd.txt").write_text(a.cmd + (f"\n--from {a.frm}" if a.frm else "") + "\n")
    for n in figs(cache, a.only.split(",") if a.only else None, a.skip.split(",") if a.skip else ()):
        js = work / a.name / f"{n}.json"; out = work / a.name / f"{n}.npz"
        if js.exists() and not a.force:
            continue
        meta = json.loads((cache / f"{n}.json").read_text())
        pal = ",".join(f"{x}={h}" for x, h in zip(meta["names"], meta["hexes"]))
        inp = work / "in" / f"{n}.npz"
        wait_ram()
        if not inp.exists() or n not in zones:
            z = np.load(cache / f"{n}.npz")
            if not inp.exists():
                np.savez(inp, v=z["v"], f=z["f"], rgb=z["frgb"])
            if n not in zones:
                zones[n] = face_zone(z["v"].astype(float), z["f"], z["l"], meta["names"]); zp.write_text(json.dumps(zones, indent=1))
            del z
        src = (work / a.frm / f"{n}.npz") if a.frm else inp
        if not src.exists():
            print(f"{n}: {src} missing, skipped"); continue
        cmd = a.cmd.format(inp=str(src).replace("\\", "/"), out=str(out).replace("\\", "/"), palette=pal, fig=n, group=meta.get("group", n),
                           zone=",".join(f"{x:.1f}" for x in zones[n]))
        t0 = time.time()
        r = subprocess.run(cmd, shell=True, cwd=str(ROOT), capture_output=True, text=True)
        secs = time.time() - t0
        (work / a.name / f"{n}.log").write_text((r.stdout or "") + "\n--- stderr\n" + (r.stderr or ""))
        if r.returncode != 0 or not out.exists():
            print(f"{n}: FAILED (exit {r.returncode}), see {work / a.name / (n + '.log')}", flush=True); continue
        wait_ram()
        P = CP.load_part(str(cache / f"{n}.npz"))
        zo = np.load(out)
        Lp = zo["l"].astype(np.int64)
        ign = P.extra["ignore"].astype(bool) if "ignore" in P.extra else None
        Lt = P.L
        if len(Lp) != len(P.L):
            # a method that CUTS triangles must say where each new face came from: parent (-> the input faces)
            if "parent" not in zo.files or int(zo["parent"].max()) >= len(P.L):
                print(f"{n}: FAILED, {len(Lp)} faces out vs {len(P.L)} and no usable parent array"); continue
            par = zo["parent"].astype(np.int64)
            from qa_az.core import Part
            Lt = P.L[par]; ign = ign[par] if ign is not None else None
            P = Part(zo["v"].astype(np.float64), zo["f"].astype(np.int64), Lt)
        rep = ES.score(P, Lt, Lp, ign, zones[n]); rep.update(name=n, method=a.name, seconds=secs, faces=int(len(Lp)))
        js.write_text(json.dumps(rep, indent=1))
        print(f"{n:12s} {secs:6.0f} s | " + " | ".join(f"{k} F@0.2 {rep[k]['F@0.2']:.3f} F@0.4 {rep[k]['F@0.4']:.3f} regions "
                                                        f"{rep[k]['region_acc_renamed']:.3f}" for k in ("all", "face", "body")), flush=True)
        del P
    return 0


def cmd_table(a):
    work = Path(a.work)
    methods = sorted(d.name for d in work.iterdir() if d.is_dir() and d.name != "in" and any(d.glob("*.json")))
    if a.methods:
        methods = [m for m in methods if m in a.methods.split(",")]
    data = {m: {p.stem: json.loads(p.read_text()) for p in (work / m).glob("*.json")} for m in methods}
    common = sorted(set.intersection(*[set(d) for d in data.values()])) if data else []
    if a.skip:
        common = [n for n in common if n not in a.skip.split(",")]
    lines = []
    for part in (a.part.split(",") if a.part else ["all", "face", "body"]):
        rows = []
        for m in methods:
            v = [data[m][n][part][a.key] for n in common]
            rows.append((float(np.mean(v)) if v else 0.0, m, v, float(np.sum([data[m][n]["seconds"] for n in common]))))
        rows.sort(reverse=True)
        lines.append(f"\n{part.upper()}  {a.key}  (mean of {len(common)} figurines every method finished; higher is better)")
        lines.append("| method | mean | seconds | " + " | ".join(n[:11] for n in common) + " |")
        lines.append("|---|---|---|" + "---|" * len(common))
        for mean, m, v, secs in rows:
            lines.append(f"| {m} | {mean:.3f} | {secs:.0f} | " + " | ".join(f"{x:.3f}" for x in v) + " |")
    txt = "\n".join(lines); print(txt)
    if a.md:
        Path(a.md).write_text(txt + "\n")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    r = sub.add_parser("run"); r.add_argument("cache"); r.add_argument("work"); r.add_argument("name")
    r.add_argument("--cmd", required=True); r.add_argument("--from", dest="frm"); r.add_argument("--only"); r.add_argument("--skip")
    r.add_argument("--force", action="store_true")
    t = sub.add_parser("table"); t.add_argument("work"); t.add_argument("--key", default="F@0.2"); t.add_argument("--part")
    t.add_argument("--md"); t.add_argument("--methods"); t.add_argument("--skip")
    a = ap.parse_args(argv)
    return cmd_run(a) if a.mode == "run" else cmd_table(a)


if __name__ == "__main__":
    sys.exit(main())
