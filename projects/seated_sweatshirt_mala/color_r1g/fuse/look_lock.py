import sys, numpy as np
from PIL import Image
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
import raycam
HEX = {0: (183,154,119), 1: (14,14,16), 2: (255,255,255), 3: (187,29,17)}
def render(path, d, up, ctr, half=9, px=500):
    z = np.load(path); V, F, L = z["v"], z["f"], z["l"]
    sc = raycam.scene_of(V, F)
    d = np.asarray(d, float); d /= np.linalg.norm(d); up = np.asarray(up, float)
    r = np.cross(d, up); r /= np.linalg.norm(r); up = np.cross(r, d)
    s = np.linspace(-half, half, px); X, Y = np.meshgrid(s, -s)
    org = np.asarray(ctr) - 60 * d + X[..., None] * r + Y[..., None] * up
    org = org.reshape(-1, 3).astype(np.float32)
    res = sc.run(org, np.repeat(d[None].astype(np.float32), len(org), 0), output=1)
    hit = res["geomID"] >= 0; pid = res["primID"]
    img = np.full((len(org), 3), 235.0)
    f = F[pid[hit]]; n = np.cross(V[f[:,1]]-V[f[:,0]], V[f[:,2]]-V[f[:,0]]); n /= np.linalg.norm(n,axis=1)[:,None]+1e-12
    sh = 0.35 + 0.65 * np.abs(n @ d)
    col = np.array([HEX.get(int(l), (0,255,0)) for l in range(4)])[np.clip(L[pid[hit]],0,3)]
    img[hit] = col * sh[:, None]
    return Image.fromarray(img.reshape(px, px, 3).clip(0,255).astype(np.uint8))
ctr = (21, -38, 104)
tiles = []
for p in ("color_r1g/final_r1i_ready.npz", "color_r1g/final_r1i_fuse.npz"):
    for d in ((0,1,0), (0.5,1,0.6), (-0.4,1,0.5)):
        tiles.append(render(p, d, (0,0,1), ctr))
W = Image.new("RGB", (1500, 1000), "white")
for i, t in enumerate(tiles): W.paste(t, ((i % 3) * 500, (i // 3) * 500))
W.save("renders/fuse_lock_before_after.png"); print("ok")
