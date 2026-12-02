"""Leak audit sheet: flat filament colours, anti-aliased, each person front | back (and right | left for the end
figures), from a finished npz (v, f, l, parent).  usage: python audit_views.py whole/final.npz ../renders/audit"""
import sys
import numpy as np
sys.path.insert(0, "../../../scripts")
import glb_check as g
from PIL import Image, ImageDraw
src, pre = sys.argv[1], sys.argv[2]
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in
                ["DEA485", "141414", "F4F4F2", "7FB2E5", "A0A0A0", "3B2216", "C8202C", "D9A520", "C49A6C", "F08CAA"]], float)
z = np.load(src); V = z["v"]; F = z["f"].astype(np.int64); L = np.asarray(z["l"]).astype(int)
person = np.load("person.npy")[np.asarray(z["parent"]).astype(np.int64)]
names = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
for p, nm in enumerate(names):
    m = person == p
    Vf = V[F[m]].reshape(-1, 3); Ff = np.arange(len(Vf)).reshape(-1, 3); Cv = np.repeat(PAL[L[m]], 3, axis=0)
    ims = g.render(Vf, Ff, Cv, [0, 180, 90, 270], size=2400)
    ims = [im.resize((im.width // 2, im.height // 2), Image.LANCZOS) for im in ims]
    W, H = ims[0].size
    sheet = Image.new("RGB", (W * 4, H + 30), "white"); d = ImageDraw.Draw(sheet)
    for i, (im, t) in enumerate(zip(ims, ["front", "back", "right", "left"])):
        sheet.paste(im, (i * W, 30)); d.text((i * W + 8, 8), f"{nm} {t}", fill=(0, 0, 0))
    sheet.save(f"{pre}_{nm}.png"); print(f"{pre}_{nm}.png", sheet.size)
