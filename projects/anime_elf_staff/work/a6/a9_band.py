import numpy as np
exec(open("a6/a9_sph.py").read().split("from PIL import Image")[0].replace('print(nm, name', 'pass  #'))
DATA = {}; exec(open("tools/a9_clay.py").read().split("DATA = {}")[1].split("def eye_masks")[0].replace("log(nm", "print(nm"))
for nm in EJ:
    d = DATA[nm]; g = d["g"]; P = g["P"]; res = np.where(d["hit"], np.linalg.norm(np.nan_to_num(P) - d["cs"], axis=2) - d["rs"], np.nan)
    W = res.shape[0]; jj, ii = np.meshgrid(np.arange(W), np.arange(W)); AA = d["ctr"][0] - 8 + (jj + .5) / PPM; BB = d["ctr"][1] + 8 - (ii + .5) / PPM
    LB = np.where(d["hit"], lb[np.clip(g["fid"], 0, None)], -1); side = (AA - d["ic"][0]) * d["out"]
    for b0 in (1.5, 0.5, -0.5, -1.5):
        row = np.argmin(np.abs(BB[:, 0] - (d["ic"][1] + b0)))
        s = "".join(f"{side[row, j]:+.1f}:{res[row, j]:+.2f}{'skw'[LB[row, j]] if 0 <= LB[row, j] < 3 else '?'} " for j in range(0, W, 6) if 2.6 < side[row, j] < 6.0)
        print(nm, "b", b0, s)
