"""The training registry: owner-approved (or owner-repainted) labelled figurines + where their texture comes from.

Every entry is read-only (projects/ is never written).  build(name, out_dir) writes ONE cache npz per model:
  v (float32 mm), f (int32), l (int16 truth label, palette order), frgb (uint8 per-face texture), ignore (bool: no
  truth / no texture), protect (bool, designed faces when the job kept a mask) + meta json (names, hexes, group).
Groups = figurines: a couple's two parts are ONE group (leave-one-figurine-out never splits them).

Texture chains (how the per-face texture of an approved, re-meshed final is found):
  family final_r15      parent -> color/printable.npz faces (rgb per face)
  football t14          tparent -> color_r1/work/e2e-4.npz faces (rgb per face)
  mala r1i              parent -> color_r1/work/base.npz faces (rgb per face)
  cgs r8 groom / bride  x 150/130 (parts are the 150 mm couple scaled to 130) + rigid ICP onto color/printable.npz
  green saree v8        rigid ICP onto intake_v8/mesh.npz (rgb per vertex); groom from the job's turn matrix
  teal bust / white tee parent -> color/printable.npz faces, rgb in color/face_rgb.npy (teal = the printed paint)
  kylo / elf READY 3MF  the PRINTED file's own paint (orca_paint_decode, slot -> filament_colour) + the object-local
                        mesh registered onto intake/mesh.npz (translation search + rigid ICP; tilt is in the build
                        transform, not in the vertices)
  elf a18l              the owner-accepted round BEFORE the a20 strengthening carries its own per-face `rgb`; labels
                        = the printed Figure_e4 (a18l + owner lower-lash fix + neck column) by nearest centroid
  saint / serpent r1    the r1 part npz carries frgb (auto_colour output); truth = r2 final (eyes EXCLUDED: the
                        owner rejected the r2 eye change)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "qa")); sys.path.insert(0, str(ROOT / "scripts" / "auto"))
sys.path.insert(0, str(ROOT))
P = ROOT / "projects"

PAL_CGS = (["skin", "black", "white", "gold", "purple"], ["#E6BAA8", "#0E0E10", "#FFFFFF", "#FFCC33", "#854C83"])
PAL_FAM = (["skin", "black", "white", "lblue", "silver", "brown", "red", "gold", "tan", "pink"],
           ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3B2216", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA"])
PAL_FDS = (["skin", "black", "white", "blue", "orange"], ["#E6BAA8", "#0E0E10", "#FFFFFF", "#01387B", "#F9A800"])
PAL_SSM = (["skin", "black", "white", "red"], ["#B79A77", "#0E0E10", "#FFFFFF", "#BB1D11"])
PAL_CGR = (["skin", "black", "white", "gold", "green", "red"], ["#E6BAA8", "#0E0E10", "#FFFFFF", "#EFC13A", "#00B51B", "#BB1D11"])
PAL_SNT = (["skin", "orange", "red", "white", "black", "gold", "brown"],
           ["#8D4931", "#F9A800", "#BB1D11", "#F4F4F2", "#141416", "#D4AF37", "#4C2C21"])

REG = {
    "cgs_groom": dict(group="cgs", pal=PAL_CGS, model="couple_gown_sherwani/color_r8/out/groom.npz",
                      chain=("icp", "couple_gown_sherwani/color/printable.npz", 150.0 / 130.0)),
    "cgs_bride": dict(group="cgs", pal=PAL_CGS, model="couple_gown_sherwani/color_r8/out/bride.npz",
                      chain=("icp", "couple_gown_sherwani/color/printable.npz", 150.0 / 130.0)),
    "family": dict(group="family", pal=PAL_FAM, model="family_70th_birthday/color_r14/final_r15.npz",
                   chain=("parent", "family_70th_birthday/color/printable.npz")),
    "football": dict(group="football", pal=PAL_FDS, model="football_dad_son/color_r1b/work/t14.npz",
                     chain=("tparent", "football_dad_son/color_r1/work/e2e-4.npz")),
    "mala": dict(group="mala", pal=PAL_SSM, model="seated_sweatshirt_mala/color_r1g/final_r1i.npz",
                 chain=("parent", "seated_sweatshirt_mala/color_r1/work/base.npz")),
    "saree_bride": dict(group="saree", pal=PAL_CGR, model="couple_green_saree/color_v8/ready/final/bride_clean.npz",
                        chain=("icp", "couple_green_saree/intake_v8/mesh.npz", None)),
    "saree_groom": dict(group="saree", pal=PAL_CGR, model="couple_green_saree/color_v8/ready/strong_d/groom.npz",
                        truth="@WC/groom_owner_after.npz",
                        chain=("icp", "couple_green_saree/intake_v8/mesh.npz", "@WC/groom_xform.json")),
    "teal_bust": dict(group="teal", pal=None, model="teal_shirt_bust/color/final/teal_shirt_bust.npz",
                      chain=("parent", "teal_shirt_bust/color/face_rgb.npy"), pal_from="teal_shirt_bust/JOB.yaml"),
    "white_tee": dict(group="whitetee", pal=None, model="white_tee_jeans/color/final/white_tee_jeans.npz",
                      chain=("parent", "white_tee_jeans/color/face_rgb.npy"), pal_from="white_tee_jeans/JOB.yaml"),
    "kylo": dict(group="kylo", pal=None, model="pet_kylo_poodle/models/print_ready/Kylo-130mm-U1-upright-READY.3mf",
                 chain=("3mf", "pet_kylo_poodle/intake/mesh.npz")),
    "elf": dict(group="elf", pal=None, model="anime_elf_staff/models/print_ready/Elf-Figure-150mm-U1-tilt45-READY.3mf",
                chain=("3mf", "anime_elf_staff/intake/mesh.npz")),
    # elf: label 3 is GOLD (the JOB palette's slot 3 says silver; the export patched the slot back to Silk Gold)
    "elf": dict(group="elf", pal=(["skin", "black", "white", "gold"], ["#B79A77", "#0E0E10", "#FFFFFF", "#EFC13A"]),
                model="anime_elf_staff/work/figure_a18l.npz", chain="rgb", style="anime",
                truth="anime_elf_staff/work/Figure_e4.npz", truth_near=True),
    "saint": dict(group="saint", pal=PAL_SNT, model="@WC/saint_r1_saint.npz", truth="saint_serpent_throne/work/r2final_saint.npz",
                  chain="frgb", exclude="@WC/saint_circles.json:eye"),
    "serpent": dict(group="saint", pal=PAL_SNT, model="@WC/saint_r1_serpent.npz", truth="saint_serpent_throne/work/r2final_serpent.npz",
                    chain="frgb"),
}
STYLE = {"cgs": "pixar", "family": "pixar", "football": "semi_real", "mala": "semi_real", "saree": "semi_real",
         "saint": "statue", "teal": "semi_real", "whitetee": "pixar", "kylo": "pixar", "elf": "anime"}
WC = Path(r"C:\Users\tejas\AppData\Local\Temp\claude\s\807956082965\scratchpad\wc")   # earlier calibration copies


def _p(s):
    s = str(s)
    return Path(s.replace("@WC", str(WC))) if s.startswith("@WC") else P / s


def face_area(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def _icp_tex(V, F, tex_path, xform):
    import wrong_colour as WC_
    t = np.load(tex_path)
    Vt = t["v"].astype(np.float64); rgb = t["rgb"].astype(np.float64)
    C = V[F].mean(1)
    T = np.eye(4)
    if isinstance(xform, float):                       # a pure scale (part scaled from the textured whole)
        C = C * xform
    elif xform:
        T = np.asarray(json.loads(_p(xform).read_text())["matrix"], float)
    T, res = WC_.icp(C, Vt, T, iters=25)
    print("   icp", res, flush=True)
    Q = C @ T[:3, :3].T + T[:3, 3]
    if len(rgb) == len(Vt):
        d, j = cKDTree(Vt).query(Q, k=4, workers=-1)
        return rgb[j].mean(1), d[:, 0]
    Ft = t["f"].astype(np.int64)
    d, j = cKDTree(Vt[Ft].mean(1)).query(Q, workers=-1)
    return rgb[j], d


def load_3mf_labels(path):
    """READY 3MF -> (V, F, per-face slot index 0.., hexes of the slots).  State 0 = the object's default extruder."""
    import re
    import zipfile
    import orca_paint_decode as OPD
    v, f, W, split, _ = OPD.decode_3mf(path)
    zf = zipfile.ZipFile(path)
    ps = json.loads(zf.read("Metadata/project_settings.config").decode())
    hexes = list(ps["filament_colour"])
    ext = 1
    try:
        ext = int(re.search(r'key="extruder" value="(\d+)"', zf.read("Metadata/model_settings.config").decode()).group(1))
    except Exception:
        pass
    S = W.argmax(1)
    S = np.where(S == 0, ext, S) - 1                    # 0-based slot
    return v.astype(np.float64), f.astype(np.int64), np.clip(S, 0, len(hexes) - 1), hexes


def register(C, Vt, tries=((0, 0, 0),)):
    """rigid registration of model points C onto texture vertices Vt: start from bbox-bottom-centre alignment (plus a few
    offsets), trimmed ICP from each, keep the best median distance."""
    import wrong_colour as WC_
    lo, hi = C.min(0), C.max(0); lt, ht = Vt.min(0), Vt.max(0)
    base = np.r_[(lt[:2] + ht[:2]) / 2 - (lo[:2] + hi[:2]) / 2, lt[2] - lo[2]]
    best = None
    for dx in (0.0, -10.0, 10.0):
        for dy in (0.0, -10.0, 10.0):
            T0 = np.eye(4); T0[:3, 3] = base + [dx, dy, 0]
            T, res = WC_.icp(C, Vt, T0, iters=30)
            if best is None or res["median_after"] < best[1]["median_after"]:
                best = (T, res)
            if best[1]["median_after"] < 0.05:
                break
        if best[1]["median_after"] < 0.05:
            break
    return best


def build(name, out_dir):
    e = REG[name]
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    o = out_dir / f"{name}.npz"
    if o.exists():
        return o
    names, hexes = e["pal"] if e["pal"] else (None, None)
    if str(e["model"]).lower().endswith(".3mf"):
        V, F, L, hexes = load_3mf_labels(_p(e["model"]))
        names = [f"slot{i + 1}" for i in range(len(hexes))]
        z = {"files": []}
        z = type("Z", (), {"files": []})()
    else:
        z = np.load(_p(e["model"]))
        V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
        L = z["l"].astype(np.int64)
    if e.get("pal_from"):
        import auto_colour as AC
        names, hexes = AC.job_palette(str(_p(e["pal_from"])))
    n = len(F)
    ignore = np.zeros(n, bool)
    if "cap" in z.files:
        ignore |= z["cap"].astype(bool)
    protect = z["protect"].astype(bool) if "protect" in z.files else np.zeros(n, bool)
    ch = e["chain"]
    if ch == "rgb":
        rgb = z["rgb"].astype(np.float64); dist = np.zeros(n)
    elif ch == "frgb":
        rgb = z["frgb"].astype(np.float64); dist = np.zeros(n)
        if "fid" in z.files:
            dist = np.where(z["fid"] >= 0, 0.0, 9.0)
    elif ch[0] == "icp":
        rgb, dist = _icp_tex(V, F, _p(ch[1]), ch[2])
    elif ch[0] == "3mf":
        t = np.load(_p(ch[1]))
        Vt = t["v"].astype(np.float64); trgb = t["rgb"].astype(np.float64)
        C = V[F].mean(1)
        T, res = register(C, Vt)
        print("   register", res, flush=True)
        Q = C @ T[:3, :3].T + T[:3, 3]
        d, j = cKDTree(Vt).query(Q, k=4, workers=-1)
        rgb, dist = trgb[j].mean(1), d[:, 0]
    else:
        key, src_path = ch
        par = z[key].astype(np.int64)
        if str(src_path).endswith(".npy"):
            srgb = np.load(_p(src_path))
        else:
            srgb = np.asarray(np.load(_p(src_path), mmap_mode="r")["rgb"])
        ok = (par >= 0) & (par < len(srgb))
        rgb = np.zeros((n, 3)); rgb[ok] = srgb[par[ok]]
        dist = np.where(ok, 0.0, 9.0)
    miss = dist > 0.6
    if miss.any() and (~miss).any():                 # no texture: nearest textured face (never a truth row)
        C = V[F].mean(1)
        j = cKDTree(C[~miss]).query(C[miss], workers=-1)[1]
        rgb[miss] = rgb[~miss][j]
    ignore |= miss
    if "truth" in e:                                   # truth on another mesh of the same surface: nearest centroid
        t = np.load(_p(e["truth"]))
        Vt = t["v"].astype(np.float64); Ft = t["f"].astype(np.int64)
        if len(Ft) == n and np.allclose(Vt[Ft[:50]], V[F[:50]]):
            L = t["l"].astype(np.int64)
        else:
            C = V[F].mean(1)
            d, j = cKDTree(Vt[Ft].mean(1)).query(C, workers=-1)
            if e.get("truth_near"):                    # same surface (+ local edits): keep our label where far
                L = np.where(d <= 0.05, t["l"].astype(np.int64)[j], L)
                print(f"   truth by nearest centroid: {np.mean(d <= 0.05):.4f} of faces within 0.05 mm", flush=True)
            else:
                L = t["l"].astype(np.int64)[j]; ignore |= d > 0.3
    if "exclude" in e:                                 # owner-rejected regions: no truth there
        fpath, key = e["exclude"].rsplit(":", 1)
        C = V[F].mean(1)
        for c in json.loads(_p(fpath).read_text()):
            if key in c["name"]:
                ignore |= np.linalg.norm(C - np.asarray(c["at"]), axis=1) <= float(c.get("radius", 2.0)) + 1.0
    np.savez(o, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.int16),
             frgb=np.clip(rgb, 0, 255).astype(np.uint8), ignore=ignore, protect=protect)
    (out_dir / f"{name}.json").write_text(json.dumps(dict(name=name, group=e["group"], names=names, hexes=hexes,
                                                          style=e.get("style", STYLE.get(e["group"], "pixar")),
                                                          model=str(_p(e["model"])), faces=n)))
    # sanity: mean texture Lab per truth label (a wrong chain shows as nonsense colours)
    import colorspace
    lab = colorspace.srgb_to_lab(np.clip(rgb, 0, 255).astype(np.uint8)).astype(float)
    A = face_area(V, F)
    print(f"  {name}: {n} faces, ignore {ignore.mean():.3f}, protect {protect.mean():.3f}", flush=True)
    for k in range(len(names)):
        m = (L == k) & ~ignore
        if m.any():
            print(f"     {names[k]:7s} {A[m].sum():9.1f} mm2  tex Lab median {np.median(lab[m], 0).round(1)}", flush=True)
    return o


if __name__ == "__main__":
    out = sys.argv[1]
    for nm in (sys.argv[2:] or list(REG)):
        print(nm, flush=True)
        build(nm, out)
