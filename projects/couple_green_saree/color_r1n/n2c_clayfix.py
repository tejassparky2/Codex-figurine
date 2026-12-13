"""r1n 2+3: fix what scripts/clay_check.py flags on the groom's collar / kurta / stole / mala, face by face, with
clay_check's OWN analysis (imported, not edited: same views, tiles, ppm 40, --relief-labels 3, --flat-max 15):
  flatrelief (gold on flat clay, small piece)  -> the majority non-gold label within 0.5 mm (white collar / green stole)
  spill of gold off a raised gold blob         -> same
  uncoloured pixels inside a raised GOLD blob  -> gold (white flecks on beads)
A face changes when >= VOTE of its judged pixels over all views carry the flag.  Zone (working frame):
x XR, z ZR, not the face masks.  Then specks and csmooth (sigma 0.35) of gold|white and gold|green near changes.
usage: n2c_clayfix.py IN OUT    env: VOTE 0.5, ZR "105,178", XR "-36,6", KINDS "flatrelief,spill,uncoloured" """
import sys, os, json, math, time, importlib.util
from types import SimpleNamespace
import numpy as np
from scipy.spatial import cKDTree
import m_common as mc
import m_cut as mk
sp = importlib.util.spec_from_file_location("clay_check", str(mc.hc.ROOT / "scripts" / "clay_check.py"))
cc = importlib.util.module_from_spec(sp); sp.loader.exec_module(cc)
VOTE = float(os.environ.get("VOTE", 0.5)); ZR = [float(x) for x in os.environ.get("ZR", "105,178").split(",")]
XR = [float(x) for x in os.environ.get("XR", "-36,6").split(",")]; KINDS = os.environ.get("KINDS", "flatrelief,spill,uncoloured").split(",")
tin, tout = sys.argv[1:3]; t0 = time.time()
z, m = mc.load_m("groom", tin)
v, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64)
Cw = z["V"][F].mean(1)
from scipy.spatial import cKDTree as _T
_dg, _ = _T(Cw[L == mc.GREEN]).query(Cw, distance_upper_bound=float(os.environ.get("GREEN_KEEP", 1.0)))
_ds, _ = _T(Cw[(L == mc.SKIN) & (Cw[:, 2] < 150)]).query(Cw, distance_upper_bound=3.0)   # cuff border by the hand
zone = ~np.isfinite(_dg) & ~np.isfinite(_ds) & (Cw[:, 1] < float(os.environ.get("YMAX", 5))) & (Cw[:, 2] > ZR[0]) & (Cw[:, 2] < ZR[1]) & (Cw[:, 0] > XR[0]) & (Cw[:, 0] < XR[1]) & ~(m["eye"] | m["frame"] | m["protect"])
if os.environ.get("BALLS"):
    _in = np.zeros(len(F), bool)
    for bb in os.environ["BALLS"].split(";"):
        x, y, zz_, r = (float(t) for t in bb.split(","))
        _in |= np.linalg.norm(Cw - np.array([x, y, zz_]), axis=1) < r
    zone &= _in
a = SimpleNamespace(ppm=40.0, tile=20.0, open=0.7, t_up=0.06, tol=0.06, ring=0.3, reach=0.42, k_crease=1.2, max_slope=60.0,
                    min_blob=0.02, min_area=0.03, min_len=0.8, relief_labels=[3], flat_max=15.0)
hexes = ["#E6BAA8", "#141416", "#F4F4F4", "#D4AF37", "#00B51B"]
model = cc.M.Model(v.astype(np.float32), F.astype(np.int32), L.astype(np.int16), hexes)
R = cc.Renderer(model, hexes); W = int(round(a.tile * a.ppm))
flag = {k: np.zeros(len(F)) for k in KINDS}; seen = np.zeros(len(F))
vz = np.unique(F[zone])
for vs in "0,0;45,0;-45,0;90,0;-90,0;135,0;-135,0;180,0;0,35;0,-35".split(";"):
    yaw, elev = (float(x) for x in vs.split(","))
    d, s, u = cc.view_dir(yaw, elev)
    us, uu = v @ s, v @ u; zs, zu = us[vz], uu[vz]
    x0, x1, z0, z1 = us.min(), us.max(), uu.min(), uu.max()
    nx, nz = int(math.ceil((x1 - x0) / a.tile)), int(math.ceil((z1 - z0) / a.tile)); cen_d = float((v @ d).mean())
    for iz in range(nz):
        for ix in range(nx):
            cx, cz = x0 + (ix + 0.5) * a.tile, z1 - (iz + 0.5) * a.tile
            if not ((zs > cx - a.tile / 2) & (zs < cx + a.tile / 2) & (zu > cz - a.tile / 2) & (zu < cz + a.tile / 2)).any():
                continue
            cam = cc.ortho_cam(s * cx + u * cz + d * cen_d, d, s, u, a.tile / 2, W)
            with R.ctx:
                ids = np.asarray(R.ids(cam)).astype(np.int64)
            if not (ids >= 0).any():
                continue
            P, cosv = cc.hits(v, F, ids, cam)
            out, lab, rel = cc.analyse(ids, P, cosv, F, L, d, a)
            okp = ids >= 0
            np.add.at(seen, ids[okp], 1)
            for k in KINDS:
                mm = out[k] & okp
                if k == "uncoloured":
                    mm &= np.isin(lab, [mc.WHITE, mc.GREEN])          # only white/green specks on raised gold (beads)
                    # dominant of the raised blob is not returned: require gold within 0.15 mm in the image
                    from scipy import ndimage as ndi
                    mm &= ndi.binary_dilation(lab == mc.GOLD, iterations=6)
                else:
                    mm &= lab == mc.GOLD
                np.add.at(flag[k], ids[mm], 1)
_, ar = mc.r6.normals(z["V"], F)
Cp = Cw; tr = cKDTree(Cp)
L2 = L.copy(); info = dict(VOTE=VOTE)
for k in KINDS:
    sel = zone & (seen > 0) & (flag[k] / np.maximum(seen, 1) >= VOTE)
    if k == "uncoloured":
        L2[sel] = mc.GOLD
    else:
        sel &= L == mc.GOLD
        idx = np.flatnonzero(sel)
        for i in idx:
            nb = np.array(tr.query_ball_point(Cp[i], 0.5), int); nl = L[nb][(L[nb] != mc.GOLD) & ~sel[nb]]
            L2[i] = (int(os.environ["TARGET"]) if os.environ.get("TARGET") else (np.bincount(nl).argmax() if len(nl) else mc.WHITE))
    info[k] = dict(faces=int(sel.sum()), mm2=round(float(ar[sel].sum()), 3))
ch = L2 != L
near = np.zeros(len(F), bool)
if ch.any():
    for i in np.flatnonzero(ch)[:: max(1, int(ch.sum() // 4000))]:
        pass
    dd, _ = cKDTree(Cp[ch]).query(Cp, distance_upper_bound=1.5); near = np.isfinite(dd)
L3 = mc.r6.clean_specks(z["V"], F, L2, near & np.isin(L2, [mc.GOLD, mc.WHITE, mc.GREEN]), [mc.GOLD, mc.WHITE, mc.GREEN], 0.05,
                        keep=z["cap"], log=lambda *x: None)
info["specks_mm2"] = round(float(ar[L3 != L2].sum()), 3); info["changed_mm2"] = round(float(ar[L3 != L].sum()), 3)
d0 = dict(v=z["V"], f=F, l=L3, cap=z["cap"], src=(m["eye"] * 1 + m["frame"] * 2 + m["protect"] * 4).astype(np.int32),
          protect=m["protect"] | m["eye"] | m["frame"])
logs = []
for pair in ((mc.GOLD, mc.WHITE), (mc.GOLD, mc.GREEN)):
    if os.environ.get("SMOOTH", "1") != "1":
        break
    reg = near if len(d0["f"]) == len(F) else np.ones(len(d0["f"]), bool)
    if len(d0["f"]) != len(F):
        C2 = d0["v"][d0["f"]].mean(1); dd, _ = cKDTree(Cp[ch]).query(C2, distance_upper_bound=1.5); reg = np.isfinite(dd)
    d0, inf = mc.csmooth.smooth_line(d0, reg, pair[0], pair[1], sigma=0.35, band=0.4, min_len=1.0, speck=0.05, artefact=0.05,
                                     name=f"{pair}", log=lambda *x: logs.append(" ".join(map(str, x))))
    info[f"csmooth_{pair[1]}"] = {k: v_ for k, v_ in inf.items() if k != "chains"}
z2 = dict(z); z2.update(V=d0["v"], f=d0["f"], l=d0["l"], cap=d0["cap"], v=np.zeros_like(d0["v"]))
sr = d0["src"]; m2 = dict(eye=(sr & 1) > 0, frame=(sr & 2) > 0, protect=(sr & 4) > 0)
op, nm = mk.topo_check(z2["f"]); info.update(open=op, nonman=nm, s=round(time.time() - t0, 1))
mc.save_m("groom", tout, z2, m2)
print(json.dumps(info)); json.dump(info, open(mc.CHK / f"n2c_{tout}.json", "w"), indent=1)
