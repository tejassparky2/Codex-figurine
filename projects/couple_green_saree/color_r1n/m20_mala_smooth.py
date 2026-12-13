"""groom mala after m2 (bead relief): strands separated but RAGGED (white gaps inside strands, gold crumbs, back-collar
strand broken: renders/m_collar_stole.jpg).  Clean like a designed strand: specks of gold / white < SPK mm2 in the
mala zone flip (gaps inside a strand -> gold, crumbs -> white), then the designed smooth line (csmooth sigma SIG) on
every gold|white chain of the zone.  usage: m20_mala_smooth.py IN OUT"""
import sys, os, json, time
import numpy as np
import m_common as mc
import m_cut as mk
SIG = float(os.environ.get("SIG", 0.45)); SPK = float(os.environ.get("SPK", 0.25))
tin, tout = sys.argv[1:3]; t0 = time.time()
z, m = mc.load_m("groom", tin)
V, F, L = z["V"], z["f"], z["l"]; C = V[F].mean(1)
dg = mk.face_dist(C, C[L == mc.GREEN], 1.01)
zone = (C[:, 2] > 112) & (C[:, 2] < 178) & (C[:, 0] > -26) & (C[:, 0] < 10) & ~(dg <= 1.0) & ~m["frame"] & ~m["protect"]
reg = zone & np.isin(L, [mc.GOLD, mc.WHITE])
L2 = mc.r6.clean_specks(V, F, L, reg, [mc.GOLD, mc.WHITE], SPK, keep=z["cap"], log=lambda *x: None)
_, ar = mc.r6.normals(V, F)
sp = dict(to_gold=round(float(ar[(L2 != L) & (L2 == mc.GOLD)].sum()), 3), to_white=round(float(ar[(L2 != L) & (L2 == mc.WHITE)].sum()), 3))
z["l"] = L2
logs = []
d = dict(v=V, f=F, l=L2, cap=z["cap"], src=(m["eye"] * 1 + m["frame"] * 2 + m["protect"] * 4).astype(np.int32), protect=m["protect"] | m["eye"] | m["frame"])
d2, inf = mc.csmooth.smooth_line(d, zone, mc.GOLD, mc.WHITE, sigma=SIG, band=0.45, min_len=1.0, speck=0.05, artefact=0.05,
                                 name="mala gold|white", log=lambda *x: logs.append(" ".join(map(str, x))))
z2 = dict(z); z2.update(V=d2["v"], f=d2["f"], l=d2["l"], cap=d2["cap"], v=np.zeros_like(d2["v"]))
sr = d2["src"]; m2 = dict(eye=(sr & 1) > 0, frame=(sr & 2) > 0, protect=(sr & 4) > 0)
op, nm = mk.topo_check(z2["f"])
info = dict(SIG=SIG, SPK=SPK, specks=sp, csmooth={k: v for k, v in inf.items() if k != "chains"}, n_chains=len(inf.get("chains", [])) if isinstance(inf.get("chains"), list) else inf.get("chains"), open=op, nonman=nm)
print("\n".join(logs[-4:])); print(json.dumps(info), f"{time.time()-t0:.0f}s")
mc.save_m("groom", tout, z2, m2)
json.dump(info, open(mc.CHK / f"m20_mala_{tout}.json", "w"), indent=1)
