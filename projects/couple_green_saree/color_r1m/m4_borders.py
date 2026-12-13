"""A / C7: designed smooth line (csmooth.smooth_line, sigma SIG, color_r8 proven tool) on every border chain of a zone,
then specks.  groom: stole (faces within NEAR mm of green, z 70-178): green|white, green|gold, gold|white.
bride: back border + neckline + bangles + hem: green|red, skin|red, gold|green, gold|red (z > 6, not the face).
usage: m4_borders.py who IN OUT"""
import sys, os, json, time
import numpy as np
import m_common as mc
import m_cut as mk
from m_common import r6
SIG = float(os.environ.get("SIG", 0.45)); NEAR = float(os.environ.get("NEAR", 1.5))
who, tin, tout = sys.argv[1:4]
t0 = time.time()
z, m = mc.load_li(who) if tin == "li" else mc.load_m(who, tin)
logs = []
def run_pair(z, m, may, a, b):
    d = dict(v=z["V"], f=z["f"], l=z["l"], cap=z["cap"], src=(m["eye"] * 1 + m["frame"] * 2 + m["protect"] * 4).astype(np.int32), protect=m["protect"] | m["eye"] | m["frame"])
    d2, inf = mc.csmooth.smooth_line(d, may, a, b, sigma=SIG, band=0.45, min_len=2.0, speck=0.05, artefact=0.05,
                                     name=f"{mk.mc_name(a)}|{mk.mc_name(b)}", log=lambda *x: logs.append(" ".join(map(str, x))))
    nadd = len(d2["f"]) - len(z["f"])
    if nadd:
        # carry masks: new faces appended by cut.split keep their parent's flags in d2['protect'] only; rebuild by parent
        pass
    z2 = dict(z); z2.update(V=d2["v"], f=d2["f"], l=d2["l"], cap=d2["cap"], v=np.zeros_like(d2["v"]))
    sr = d2["src"]; m2 = dict(eye=(sr & 1) > 0, frame=(sr & 2) > 0, protect=(sr & 4) > 0)
    return z2, d2, inf, m2
pairs = {"groom": [(mc.GREEN, mc.WHITE), (mc.GREEN, mc.GOLD), (mc.GOLD, mc.WHITE)],
         "bride": [(mc.GREEN, mc.RED), (mc.SKIN, mc.RED), (mc.GOLD, mc.GREEN), (mc.GOLD, mc.RED)]}[who]
infos = []
for a, b in pairs:
    V, F, L = z["V"], z["f"], z["l"]
    C = V[F].mean(1)
    if who == "groom":
        dg = mk.face_dist(C, C[L == mc.GREEN], NEAR + 0.01)
        may = (C[:, 2] > 70) & (C[:, 2] < 178) & (dg <= NEAR)
    else:
        aa, bb, hh = mc.hc.abh(who, C)
        face = (np.abs(aa) < 14) & (bb > -12) & (hh > -14)
        may = (C[:, 2] > 6) & ~face
        if mc.GOLD in (a, b):           # necklaces (beads, accepted shapes) keep their outline: only bangles / hems
            may &= C[:, 2] < 130
    nf = len(F)
    z2, d2, inf, m = run_pair(z, m, may, a, b)
    z = z2
    infos.append(dict(pair=f"{mk.mc_name(a)}|{mk.mc_name(b)}", **{k_: v_ for k_, v_ in inf.items() if k_ != "chains"},
                      n_chains=len(inf.get("chains", [])) if isinstance(inf.get("chains"), list) else inf.get("chains")))
op, nm = mk.topo_check(z["f"])
print("\n".join(logs[-12:])); print(json.dumps(infos)); print("open", op, "nonman", nm, f"{time.time()-t0:.0f}s")
mc.save_m(who, tout, z, m)
json.dump(dict(SIG=SIG, NEAR=NEAR, pairs=infos, open=op, nonman=nm), open(mc.CHK / f"m4_{who}_{tout}.json", "w"), indent=1)
