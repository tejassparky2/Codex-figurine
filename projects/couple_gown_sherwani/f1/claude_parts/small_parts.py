"""F1 small-parts stage (Claude lane): jewellery, hands and the watch, traced on the SCULPT by shape fits, on the
130 mm parts after `protect` (run_fast.sh), before the fixtures / export.

The per-job config (small_parts.json) only says WHICH features exist, on which part, with one rough anchor point
each (the detectors refine it: wrist axis, case ring, raised band, crease-bounded object).  Every feature runs on a
crop of its part (crop.py: a few 10 k faces, spliced back; the crop border must stay untouched).

usage: small_parts.py in_dir out_dir [--config small_parts.json] [--only id,id] [--skip id,id]
writes out_dir/{bride,groom}.npz (same fields) and out_dir/small_parts.json (per feature: seconds, numbers)."""
import sys, json, time, argparse, importlib
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import r6, crop

MODULES = {"hand": "sp_hand", "watch": "sp_watch", "necklace": "sp_necklace", "bangles": "sp_bangle",
           "earring": "sp_earring", "limb": "sp_limb", "smooth_edge": "sp_edge", "specks": "sp_specks"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ind"); ap.add_argument("outd")
    ap.add_argument("--config", default=str(H / "small_parts.json"))
    ap.add_argument("--only"); ap.add_argument("--skip")
    ap.add_argument("--whole", action="store_true", help="work on the intact group in its original frame")
    a = ap.parse_args(argv)
    t00 = time.time()
    cfg = json.loads(Path(a.config).read_text())
    feats = [f for f in cfg["features"] if not f.get("off")]
    if a.only:
        feats = [f for f in feats if f["id"] in a.only.split(",")]
    if a.skip:
        feats = [f for f in feats if f["id"] not in a.skip.split(",")]
    parts = sorted({f["part"] for f in cfg["features"]})
    outd = Path(a.outd); outd.mkdir(parents=True, exist_ok=True)
    D = {p: r6.load(Path(a.ind) / f"{p}.npz") for p in (("whole",) if a.whole else ("bride", "groom"))}
    nf0 = {p: len(D[p]["f"]) for p in D}
    rep = {"features": {}, "load_s": round(time.time() - t00, 2)}
    for ft in feats:
        t = time.time()
        mod = importlib.import_module(MODULES[ft["type"]])
        info = {}

        def fn(sub, ft=ft, mod=mod):
            out, inf = mod.run(sub, ft)
            info.update(inf)
            return out
        try:
            part = "whole" if a.whole else ft["part"]
            D[part], _ = crop.on_crop(D[part], ft.get("crop_at", ft["at"]), ft.get("crop_r", 12.0), fn)
            info["seconds"] = round(time.time() - t, 2)
        except Exception as e:                      # a feature that fails leaves its part unchanged
            import traceback; traceback.print_exc()
            info = {"error": repr(e), "seconds": round(time.time() - t, 2)}
        rep["features"][ft["id"]] = info
        print(f"  {ft['id']:<22s} {info.get('seconds')} s", flush=True)
    t = time.time()
    for p, d in D.items():
        r6.save(outd / f"{p}.npz", d)
        rep[f"{p}_faces"] = [nf0[p], len(d["f"])]
        rep[f"{p}_edges_open_nonmanifold"] = r6.edge_stats(d["f"])
    rep["save_s"] = round(time.time() - t, 2)
    rep["total_s"] = round(time.time() - t00, 2)
    (outd / "small_parts.json").write_text(json.dumps(rep, indent=1, default=float))
    print(json.dumps({k: v for k, v in rep.items() if k != "features"}))


if __name__ == "__main__":
    main()
