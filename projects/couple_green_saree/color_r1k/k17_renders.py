"""r1k3 renders: k3_faces_vs_art.jpg (art | r1k2 | r1k3), k3_bride_owner_view.jpg (owner's side camera, lit:
r1k2 | r1k3 | grey clay, the 4 circles marked), k3_zoom.jpg (120 px/mm per circle, yaw 0 and +35: grey | r1k2 | r1k3)."""
import sys; sys.path.insert(0, '.')
import numpy as np
from PIL import Image, ImageDraw
import k_common as kc
from k_common import hc, ffcam, rv, r1e
z0 = hc.load("bride", kc.WORK / "bride_k.npz"); z1 = hc.load("bride", kc.WORK / "bride_k3.npz")
l0, l1 = hc.look(z0), hc.look(z1)
o, eu, ev, en, _ = hc.frame("bride")
CIRC = {"1": (-1.6, 2.1, 0.9), "2": (-2.55, 0.1, 0.6), "3": (5.9, 1.8, 0.9), "4": (2.0, -3.7, 1.3), "3b": (-6.5, 1.5, 0.9)}
# 1 faces vs art (bride)
c = ffcam.cam(o, eu, ev, en, (0.0, -0.6), 7.2, 720, fov_deg=4.0)
art = Image.open(hc.ART).convert("RGB").crop((352, 82, 443, 158)); art = art.resize((720, int(art.height * 720 / art.width)), Image.LANCZOS)
r1e.row([rv.label(art, "art (bride)"), rv.label(ffcam.shot(l0, c), "bride r1k2"), rv.label(ffcam.shot(l1, c), "bride r1k3")]).save(kc.REN / "k3_faces_vs_art.jpg", quality=92)
# 2 owner view
V = z1["V"]; C = V[z1["f"]].mean(1); A = hc.abh("bride", C)
co = ffcam.cam(o, eu, ev, en, (0.6, -0.4), 7.5, 900, yaw=35.0, fov_deg=4.0)
ims = [ffcam.shot(l0, co, mode="lit"), ffcam.shot(l1, co, mode="lit"), ffcam.shot(l1, co, mode="grey")]
ims = [im if isinstance(im, Image.Image) else Image.fromarray(im) for im in ims]
mmpx = co.mm_per_px(np.linalg.norm(np.asarray(co.eye) - o))
for im in ims:
    d = ImageDraw.Draw(im)
    for k, (a0, b0, r) in CIRC.items():
        near = np.hypot(A[0] - a0, A[1] - b0) < 0.15
        P = C[near][np.argmax(A[2][near])]
        x, y, _ = co.project(P)[0]; rp = r / mmpx
        d.ellipse([x - rp, y - rp, x + rp, y + rp], outline=(220, 0, 0), width=3); d.text((x + rp * 0.75, y - rp), k, fill=(220, 0, 0))
r1e.row([rv.label(ims[0], "r1k2 lit (owner's side, yaw +35)"), rv.label(ims[1], "r1k3 lit"), rv.label(ims[2], "r1k3 grey clay")]).save(kc.REN / "k3_bride_owner_view.jpg", quality=92)
# 3 zooms 120 px/mm
SP = {"1 R brow head": (-1.7, 2.1, 1.0), "2 R eye inner corner": (-2.6, 0.1, 0.8), "3 L brow tail": (5.7, 1.9, 1.2), "3b R brow tail (check)": (-6.4, 1.6, 1.2), "4 nath": (2.0, -3.7, 1.6)}
rows = []
for nm, (a0, b0, half) in SP.items():
    for yaw in (0.0, 35.0):
        cz = ffcam.cam(o, eu, ev, en, (a0, b0), half, int(2 * half * 120), yaw=yaw, fov_deg=4.0)
        rows.append(r1e.row([rv.label(ffcam.shot(l1, cz, mode="grey"), f"{nm} y{yaw:+.0f} grey (r1k3 mesh)"),
                             rv.label(ffcam.shot(l0, cz), "r1k2"), rv.label(ffcam.shot(l1, cz), "r1k3"),
                             rv.label(ffcam.shot(l1, cz, mode="lit"), "r1k3 lit")]))
r1e.col(rows).save(kc.REN / "k3_zoom.jpg", quality=90)
print("ok")
