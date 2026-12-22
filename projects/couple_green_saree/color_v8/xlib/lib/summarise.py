"""collect every score into color_v8x/scores/summary.json and print markdown tables (one per head).
usage: summarise.py METHOD ..."""
import sys, json, re
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

S = C.X / "scores"
methods = sys.argv[1:]
LW2 = {"hybB_m8m9lash": "hybB", "hybD_m4m9lashP": "hybD", "lashP": "lash425_planar"}
RT = {"base": None, "m1": "m1_ridge/{w}.json", "m2": "m2_hairheight/{w}.json", "m2_local": "m2_hairheight/{w}_local.json",
      "m3": "m3_diffrender/{w}.json", "m4": "m4_facefit/{w}.json", "m5": "m5_geodesic/{w}.json", "m7": "m7_sdf/{w}.json",
      "m8": "m8_gate/{w}.json", "m9": "m9_curvenet/{w}.json", "m10": "m10_harmonic/{w}.json", "m11": "m11_logmap/{w}.json",
      "m7_on_m8": "m7_sdf/{w}_on_m8.json", "hybA_m7m9lash": "hybrid/{w}_A.json", "hybB_m8m9lash": "hybrid/{w}_B.json"}
allr = {}
for who in ("groom", "bride"):
    rows = []
    for m in methods:
        p = S / f"{m}_{who}.json"
        if not p.exists():
            continue
        r = json.load(open(p))
        rt = None
        if RT.get(m):
            q = C.X / RT[m].format(w=who)
            if q.exists():
                rt = json.load(open(q)).get("runtime_s")
        if m == "m3":
            t = C.X / "m3_diffrender/runtime.txt"
            if t.exists():
                mm = re.findall(rf"{who} total (\d+) s", t.read_text())
                rt = float(mm[-1]) if mm else rt
        saw = S / f"saw_{m}_{who}.json"
        sw = json.load(open(saw)) if saw.exists() else None
        hf = S / f"hair_{m}_{who}.txt"
        he = None
        if hf.exists():
            t = hf.read_text(errors="ignore")
            mm = re.search(r"HAIR_EDGE (\w+): (\d+)/\d+ head\(s\) flagged \(notches=(\d+), slivers=(\d+), specks=(\d+)\)", t)
            if mm:
                he = dict(verdict=mm.group(1), notches=int(mm.group(3)), slivers=int(mm.group(4)), specks=int(mm.group(5)))
                for feat in ("hairline", "brows", "eye_lash"):
                    m2 = re.search(rf"{feat}\s*: len=\s*([\d.]+) wig=([\d.]+) maxLW=([\d.]+) rms=([\d.]+) notches=\s*(\d+)", t)
                    if m2:
                        he[feat] = dict(len=float(m2.group(1)), wig=float(m2.group(2)), rms=float(m2.group(4)), notches=int(m2.group(5)))
        lw2 = json.load(open(S / "lash_width2.json")).get(LW2.get(m, m) + "_" + who) if (S / "lash_width2.json").exists() else None
        lw = r["lash"]
        lmed = np.nanmean([lw[e]["median"] for e in lw]); lp05 = np.nanmin([lw[e]["p05"] for e in lw])
        lsm = np.nanmean([lw[e]["std_over_mean"] for e in lw]); lgap = sum(lw[e]["gap_mm"] for e in lw)
        row = dict(method=m, runtime_s=rt, iou=r["iou"], contour=r["contour_mm"], islands=r["islands"],
                   lash=dict(median=round(float(lmed), 3), p05=round(float(lp05), 3), std_over_mean=round(float(lsm), 3),
                             gap_mm=round(float(lgap), 3), per_eye=lw),
                   edge=r.get("edge_quality"), saw=None if sw is None else dict(spots=len(sw.get("spots", [])), mm2=sw.get("area_mm2")),
                   hair_edge=he, lash2=lw2)
        rows.append(row)
    allr[who] = rows
    f = lambda v, n=3: "-" if v is None or (isinstance(v, float) and np.isnan(v)) else (f"{v:.{n}f}" if isinstance(v, float) else str(v))
    print(f"\n### {who}\n")
    print("| method | IoU brows | IoU eye white | IoU iris | IoU lash | IoU hair | brow contour med/p95 mm | hair contour med/p95 mm | islands <0.5 mm2 (n / mm2) | lash median / p05 / std-mean / gap mm | edge p95 mm / >0.03 | sawtooth spots / mm2 | hair_edge | runtime s |")
    print("|" + "---|" * 14)
    for r in rows:
        c = r["contour"]
        cb = "-" if c["brows"] is None else f"{c['brows'][0]:.2f}/{c['brows'][1]:.2f}"
        ch = "-" if c["hair"] is None else f"{c['hair'][0]:.2f}/{c['hair'][1]:.2f}"
        e = r["edge"] or {}
        sw = r["saw"]; he = r["hair_edge"]
        print(f"| {r['method']} | {f(r['iou']['brows'])} | {f(r['iou']['eye_white'])} | {f(r['iou']['iris'])} | {f(r['iou']['lash'])} | "
              f"{f(r['iou']['hair'])} | {cb} | {ch} | {r['islands']['n']} / {r['islands']['mm2']:.2f} | "
              f"{r['lash']['median']:.2f} / {r['lash']['p05']:.2f} / {r['lash']['std_over_mean']:.2f} / {r['lash']['gap_mm']:.2f} | "
              f"{f(e.get('p95_mm'), 4)} / {f(e.get('frac_gt_0.03'), 3)} | "
              f"{'-' if sw is None else str(sw['spots']) + ' / ' + f(sw['mm2'], 3)} | "
              f"{'-' if he is None else he['verdict'] + ' n' + str(he['notches']) + ' s' + str(he['slivers']) + ' k' + str(he['specks'])} | {f(r['runtime_s'], 1)} |")
    print(f"\n#### {who}: edges (hair_edge_score wig / rms / notches per feature) and front-view lash width (lash_width2)\n")
    print("| method | hairline wig / rms / notches | brows wig / rms / notches | eye_lash wig / notches | lash L median / std-mean | lash R median / std-mean |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        he = r["hair_edge"] or {}
        def hf(k):
            v = he.get(k)
            return "-" if v is None else f"{v['wig']:.3f} / {v['rms']:.4f} / {v['notches']}"
        el = he.get("eye_lash")
        l2 = r["lash2"] or {}
        def lf(k):
            v = l2.get(k)
            return "-" if not v else f"{v['median']:.3f} / {v['std_over_mean']:.3f}"
        print(f"| {r['method']} | {hf('hairline')} | {hf('brows')} | {'-' if el is None else str(el['wig']) + ' / ' + str(el['notches'])} | {lf('eye_l')} | {lf('eye_r')} |")
json.dump(allr, open(S / "summary.json", "w"), indent=1)
