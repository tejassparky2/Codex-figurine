"""Sheet: PartField clusters on the full-res elf (nearest-centroid transfer from the 150 k decimated mesh).
Rows = our colour labels (reference), agglo 10/20/40, kmeans 20.  Columns = full front, full side, head front,
head side.  Adjacent clusters get different colours (greedy graph colouring)."""
import sys, numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/tools")
import rv
W = r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work"; O = W + "/partfield"
PAL = ["#E6194B", "#3CB44B", "#FFE119", "#4363D8", "#F58231", "#911EB4", "#42D4F4", "#F032E6", "#BFEF45",
       "#FABED4", "#469990", "#DCBEFF", "#9A6324", "#800000", "#AAFFC3", "#808000", "#FFD8B1", "#000075",
       "#A9A9A9", "#FFFFFF", "#000000", "#6A5ACD", "#FF7F50", "#2E8B57"]
d = np.load(W + "/figure_a5.npz"); V = d["v"]; F = d["f"]; L = d["l"]
dd = np.load(O + "/data_dec.npz"); C = np.load(O + "/clusters.npz")
_, near = cKDTree(dd["v"][dd["f"]].mean(1)).query(V[F].mean(1), workers=-1)
# face adjacency on decimated mesh -> cluster adjacency
fd = dd["f"]; e = np.sort(np.concatenate([fd[:, [0, 1]], fd[:, [1, 2]], fd[:, [2, 0]]]), 1)
fid = np.tile(np.arange(len(fd)), 3); key = e[:, 0].astype(np.int64) * 10**7 + e[:, 1]
o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]; pairs = np.stack([fid[o][:-1][same], fid[o][1:][same]], 1)
def colour(c):
    n = c.max() + 1; cp = np.unique(np.sort(c[pairs], 1), axis=0); cp = cp[cp[:, 0] != cp[:, 1]]
    nb = [set() for _ in range(n)]
    for a, b in cp: nb[a].add(b); nb[b].add(a)
    col = -np.ones(n, int)
    for i in np.argsort([-len(s) for s in nb]):
        used = {col[j] for j in nb[i]}; col[i] = next(k for k in range(len(PAL)) if k not in used)
    return col[c]
sk = L == 0; P = V[F].mean(1); hz = P[sk & (P[:, 2] > 95)]
head = hz.mean(0); head[2] = (hz[:, 2].min() + V[:, 2].max()) / 2; hh = (V[:, 2].max() - hz[:, 2].min()) / 2 + 4
full = np.array([(V[:, 0].min() + V[:, 0].max()) / 2, 0, V[:, 2].max() / 2]); fh = V[:, 2].max() / 2 + 3
rows = [("our colour labels", L, rv.HEXPV)] + [(k, colour(C[k])[near], PAL) for k in
        ["agglo10", "agglo20", "agglo40", "agglo150", "kmeans20"] if k in C]
S = 420; sheet = Image.new("RGB", (4 * S + 150, len(rows) * S), "white"); dr = ImageDraw.Draw(sheet)
look = None
for r, (name, lab, hexes) in enumerate(rows):
    look = rv.Look(V, F, lab, hexes)
    shots = [(full, fh, 0), (full, fh, 90), (head, hh, 0), (head, hh, 90)]
    for c, (p, h, yaw) in enumerate(shots):
        im, _ = look.shot(p, h, yaw=yaw, elev=0, W=S, mode="lit")
        sheet.paste(im.convert("RGB").resize((S, S)), (150 + c * S, r * S))
    n = int(lab.max() + 1) if name != "our colour labels" else 0
    dr.text((8, r * S + 10), name + ("\n%d clusters" % len(np.unique(C[name])) if n else ""), fill="black")
dr.text((8, len(rows) * S - 40), "cols: full front | full side\n| head front | head side", fill="black")
sheet.save(O + "/partfield_clusters_sheet.png"); print("saved", sheet.size, "head", head, hh)
