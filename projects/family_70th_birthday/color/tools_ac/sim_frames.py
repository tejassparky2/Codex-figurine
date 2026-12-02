"""Assembly ANIMATION from the real print files: the six printed people come apart, then are glued in the planned order
along the simulated slide paths and lowered into the base pockets.  Same meshes as sim_assembly.py (print 3MF moved
back by its placement offset), base from base/out/assembled.npz.  Filament colours, flat studio light.
Writes  <out>.gif  (the whole sequence)  and  <out>_steps.jpg  (one panel per step, numbered).
usage: python sim_frames.py renders/assembly_sim
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parents[1]
JOB = H.parent
ROOT = JOB.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects" / "family_portrait_compare" / "new_frames"))
import mesh3mf  # noqa: E402
import raycam  # noqa: E402

out = Path(sys.argv[1])
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA",
       "#2A2A2A"]                                                    # 10 = base body (dark grey so its edges read)
B = np.load(JOB / "base" / "out" / "assembled.npz")
off = B["fig_off"].astype(float)
P = {}
for n in NAMES:
    f = JOB / "models" / "parts" / f"Family70-{n.capitalize()}-U1.3mf"
    pl = json.load(open(str(f) + ".placement.json"))
    tm = mesh3mf.read_3mf(f)
    V = np.vstack([np.asarray(m.vertices, float) for m in tm.meshes]) - np.array(pl["offset"]) + off
    F = np.vstack([np.asarray(m.triangles, np.int64) for m in tm.meshes])
    z = np.load(H / "parts" / f"{n}.npz")                             # labels: same faces as the part (checked by sim)
    L = z["l"].astype(int) if len(z["l"]) == len(F) else np.zeros(len(F), int)
    P[n] = (V, F, L)
PLQ = {0: 1, 1: 2, 2: 6}                                              # plaque Black / White / Red -> palette
base = (B["bv"].astype(float), B["bf"].astype(np.int64), np.full(len(B["bf"]), 10))
plaque = (B["pv"].astype(float), B["pf"].astype(np.int64), np.array([PLQ.get(int(x), 2) for x in B["pl"]]))

D1 = np.array([0.50, 0.86, -0.10]); D1 /= np.linalg.norm(D1)         # girl into dad
D2 = np.array([-0.84, 0.38, 0.40]); D2 /= np.linalg.norm(D2)         # dad + girl into grandma
D3 = np.array([0.81, 0.51, -0.29]); D3 /= np.linalg.norm(D3)         # boy into mom
OUT, LIFT = 28.0, 30.0


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def pose(s):
    """s in [0, 6]: 0 all apart, 1 girl in, 2 dad+girl in, 3 boy in, 4 grandpa down, 5 trio down, 6 mom+boy down."""
    a = [ease(s - k) for k in range(6)]
    sh = {n: np.zeros(3) for n in NAMES}
    sh["girl"] += -(1 - a[0]) * OUT * D1
    sh["grandma"] += (1 - a[1]) * OUT * D2                           # grandma comes in onto dad + girl (as in the notes)
    sh["boy"] += -(1 - a[2]) * OUT * D3
    for k, grp in ((3, ["grandpa"]), (4, ["grandma", "dad", "girl"]), (5, ["mom", "boy"])):
        for n in grp:
            sh[n] += np.array([0, 0, (1 - a[k]) * LIFT])
    return sh


def scene_mesh(s):
    sh = pose(s)
    Vs, Fs, Ls, k = [], [], [], 0
    for V, F, L in [(P[n][0] + sh[n], P[n][1], P[n][2]) for n in NAMES] + [base, plaque]:
        Vs.append(V); Fs.append(F + k); Ls.append(L); k += len(V)
    return np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls)


V0, _, _ = scene_mesh(0)
lo, hi = np.minimum(V0.min(0), B["bv"].min(0)), np.maximum(V0.max(0), B["bv"].max(0))
VIEW = np.array([0.30, 1.0, -0.42])
d, r, u = raycam.basis(VIEW)
corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
pr, pu = corners @ r, corners @ u
centre = ((pr.max() + pr.min()) / 2) * r + ((pu.max() + pu.min()) / 2) * u + ((lo + hi) / 2 @ d) * d
hw, hh = (pr.max() - pr.min()) / 2 + 6, (pu.max() - pu.min()) / 2 + 6
CAP = ["the six people as printed (upright, each on its own)",
       "1  girl slides into dad's side",
       "2  grandma slides in: her cuff to her hand, dad's arm to his shoulder",
       "3  boy slides in under mom's hand",
       "4  grandpa drops into his shoe pockets",
       "5  grandma + dad + girl drop into theirs",
       "6  mom + boy drop in: finished"]
try:
    font = ImageFont.truetype("arial.ttf", 22)
except OSError:
    font = ImageFont.load_default()


def frame(s, px, cap):
    V, F, L = scene_mesh(s)
    img, _, _ = raycam.render(V, F, L, HEX, VIEW, centre, hw, hh, px=px)
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text((12, 8), cap, fill=(20, 20, 20), font=font)
    return im


# GIF: hold at each step, ease between
gif, px = [], 2 * hw / 720
plan = [(0.0, 6)] + [(k + t, 1) for k in range(6) for t in np.linspace(0.1, 1.0, 10)] + [(6.0, 10)]
for s, hold in plan:
    cap = CAP[int(np.floor(s + 1e-6))] if abs(s - round(s)) < 1e-6 else CAP[int(np.floor(s)) + 1]
    im = frame(s, px, cap)
    gif += [im.convert("P", palette=Image.ADAPTIVE, colors=96)] * hold
    print(f"frame s={s:.2f}", flush=True)
gif[0].save(out.with_suffix(".gif"), save_all=True, append_images=gif[1:], duration=110, loop=0, optimize=True)
# steps sheet
tiles = [frame(float(k), 2 * hw / 900, CAP[k]) for k in range(7)]
w, h = tiles[0].size
sheet = Image.new("RGB", (w * 4, h * 2), "white")
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % 4) * w, (i // 4) * h))
# last cell: the approved art with base
art = Image.open(JOB / "input" / "render_with_base.png").convert("RGB")
art.thumbnail((w, h))
sheet.paste(art, (3 * w + (w - art.width) // 2, h + (h - art.height) // 2))
ImageDraw.Draw(sheet).text((3 * w + 12, h + 8), "approved art", fill=(20, 20, 20), font=font)
sheet.save(Path(str(out) + "_steps.jpg"), quality=88)
print("wrote", out.with_suffix(".gif"), Path(str(out) + "_steps.jpg"), sheet.size)
