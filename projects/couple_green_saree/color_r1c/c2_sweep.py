"""r1c edge sweep (owner 2026-12-08: "see pixel by pixel every edges all 3 dimensions"): autocheck's own detectors
(island, strand, jaggy, contact; every size, no protect) on many more views than the gate's six yaws and at higher
resolution: yaw 0, +-30, +-60, +-90, +-120, +-150, 180 at elevation 0, +35 (above) and -35 (below), plus straight down
and straight up, at PPM px/mm, tiled.  Findings are clustered in 3D (CLUSTER_MM) into spots; a spot's score = its
largest finding area x kind weight x sqrt(views that see it).  Writes spots.json and a crop sheet of the TOP spots
(flat filament colours next to the grey sculpt, from the view that found the spot).
usage: c2_sweep.py part.npz out_dir [--ppm 40] [--top 30] [--views full|quick] [--min-mm2 0.03]"""
import sys, json, math, time, argparse
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(H.parent / "color_r1"))
import autocheck as AC
from pipeline import model as M
from pipeline.camera import Camera
import rv
from PIL import Image, ImageDraw

NAMES = ["skin", "black", "white", "gold", "green", "red"]
PAL = ["#E6BAA8", "#0E0E10", "#FFFFFF", "#FFCC33", "#00B51B", "#BB1D11"]
W_KIND = {"island": 1.0, "strand": 1.0, "contact": 1.2, "jaggy": 0.6}
CLUSTER_MM = 1.2


def views(kind):
    yaws = (0, -30, 30, -60, 60, -90, 90, -120, 120, -150, 150, 180)
    if kind == "quick":
        return [(y, 0) for y in (0, -60, 60, 180)]
    out = [(y, e) for e in (0, 35, -35) for y in yaws]
    return out + [(0, 90), (0, -90)]


def cams(V, yaw, elev, ppm, tile=AC.TILE_MM):
    a, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
    if abs(d[2]) > 0.99:
        s = np.array([1.0, 0, 0]); s -= d * (s @ d); s /= np.linalg.norm(s)
    else:
        s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s)
    up = np.cross(s, d)
    pts = V[:: max(1, len(V) // 300000)].astype(float)
    u, w, dd = pts @ s, pts @ up, pts @ d
    u0, u1, w0, w1 = u.min() - 1, u.max() + 1, w.min() - 1, w.max() + 1
    nu, nw = max(1, math.ceil((u1 - u0) / tile)), max(1, math.ceil((w1 - w0) / tile))
    su, sw = (u1 - u0) / nu, (w1 - w0) / nw
    mg = AC.MARGIN_MM
    Wp, Hp = int(round((su + 2 * mg) * ppm)), int(round((sw + 2 * mg) * ppm))
    cen_d, dmin = float(dd.mean()), float(dd.min())
    fov = math.radians(AC.FOV)
    for i in range(nu):
        for j in range(nw):
            uc, wc = u0 + (i + 0.5) * su, w1 - (j + 0.5) * sw
            if not ((np.abs(u - uc) < su) & (np.abs(w - wc) < sw)).any():
                continue
            dist = (sw / 2 + mg) / math.tan(fov / 2)
            tgt = s * uc + up * wc + d * cen_d
            eye = tgt - d * (dist + (cen_d - dmin) + 5)
            yield Camera(eye.tolist(), d.tolist(), s.tolist(), up.tolist(), fov, Wp, Hp,
                         near=float(dist * 0.5), far=float(dist * 2 + 400),
                         view={"name": f"y{yaw:+.0f}e{elev:+.0f}_{i}_{j}", "angle": yaw, "elev": elev,
                               "margin_px": int(round(mg * ppm))})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("out")
    ap.add_argument("--ppm", type=float, default=40.0); ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--views", default="full"); ap.add_argument("--min-mm2", type=float, default=0.03)
    ap.add_argument("--no-crops", action="store_true")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    z = np.load(a.model)
    V = np.asarray(z["v"], np.float32); F = np.asarray(z["f"], np.int32); L = np.asarray(z["l"]).astype(np.int16)
    hexes = PAL
    sc = AC.Scene(V, F, L, hexes, None)
    t0 = time.time(); found = []
    with sc.R.ctx:
        for (yw, el) in views(a.views):
            for cam in cams(V, yw, el, a.ppm):
                f, _, _ = AC.analyse(sc, cam, ("island", "strand", "jaggy", "contact"))
                for x in f:
                    x["yaw"], x["elev"] = yw, el
                found += [x for x in f if x["area_mm2"] >= a.min_mm2]
    t1 = time.time()
    # cluster
    P = np.array([f["at"] for f in found]) if found else np.zeros((0, 3))
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    spots = []
    if len(P):
        pairs = cKDTree(P).query_pairs(CLUSTER_MM, output_type="ndarray")
        from scipy.sparse import coo_matrix
        G = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(P), len(P)))
        _, lab = connected_components(G, directed=False)
        for c in np.unique(lab):
            mem = [found[i] for i in np.flatnonzero(lab == c)]
            best = max(mem, key=lambda f: f["area_mm2"] * W_KIND[f["kind"]])
            nv = len({f["view"] for f in mem})
            kinds = sorted({f["kind"] for f in mem})
            pairs_ = sorted({f"{NAMES[f['from']]}>{NAMES[f['to']]}" for f in mem if f["from"] >= 0})
            gate = any(f["kind"] in ("island", "strand", "contact") and f["area_mm2"] >= 0.5 for f in mem)
            spots.append(dict(at=np.round(np.mean([f["at"] for f in mem], 0), 2).tolist(),
                              score=round(best["area_mm2"] * W_KIND[best["kind"]] * math.sqrt(nv), 3),
                              max_mm2=best["area_mm2"], kind=best["kind"], kinds=kinds, pairs=pairs_, views=nv,
                              best_view=[best["yaw"], best["elev"]], at_best=best["at"], gate_size=gate,
                              n=len(mem)))
    spots.sort(key=lambda s: -s["score"])
    by = {}
    for f in found:
        by[f["kind"]] = by.get(f["kind"], 0) + 1
    summ = {"model": a.model, "findings": len(found), "by_kind": by, "spots": len(spots),
            "spots_ge_0.5": sum(s["gate_size"] for s in spots), "spots_ge_0.2": sum(s["max_mm2"] >= 0.2 for s in spots),
            "sweep_s": round(t1 - t0, 1), "ppm": a.ppm, "views": a.views}
    json.dump({"summary": summ, "spots": spots}, open(out / "spots.json", "w"), indent=0)
    print(json.dumps(summ))
    if not a.no_crops and spots:
        lk = rv.Look(V, F, L, rv.HEXPV)
        tiles = []
        for k, s in enumerate(spots[:a.top]):
            yw, el = s["best_view"]
            g, _ = lk.shot(s["at_best"], 2.2, yw, el, 260, mode="grey")
            fl, _ = lk.shot(s["at_best"], 2.2, yw, el, 260, mode="flat")
            for im in (g, fl):
                dr = ImageDraw.Draw(im); dr.ellipse((100, 100, 160, 160), outline=(255, 0, 255), width=2)
            pair = Image.new("RGB", (520, 260), "white"); pair.paste(g, (0, 0)); pair.paste(fl, (260, 0))
            rv.label(pair, f"#{k} {s['kind']} {s['max_mm2']:.2f} {','.join(s['pairs'][:2])} v{s['views']} y{yw}e{el} {s['at']}")
            tiles.append(pair)
        for b in range(0, len(tiles), 10):
            rv.grid(tiles[b:b + 10], 2).save(out / f"top_{b // 10}.png")
        print("crops", len(tiles))


if __name__ == "__main__":
    main()
