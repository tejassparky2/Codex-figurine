"""Render a labelled npz at the fitted art camera, pasted into the art canvas with the same bbox map as k8, and save
art | model | blend crops of the eyes.  usage: k10_artview.py final.npz out.png"""
import sys, json, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/tools"); import rv
from PIL import Image
cj = json.load(open("work/artcam.json")); A0 = cj["art_bbox"]
art = Image.open("approved/kylo_order_art.png").convert("RGB")
d = np.load(sys.argv[1]); HEX = ["#8D4931", "#141416", "#F4F4F4"]
lk = rv.Look(d["v"].astype(np.float32), d["f"].astype(np.int32), d["l"].astype(np.int16), HEX)
W = 2400
img, cam = lk.shot(np.array(cj["c"]), cj["half"], yaw=cj["yaw"], elev=cj["elev"], W=W, mode="lit")
ids, _ = lk.ids(np.array(cj["c"]), cj["half"], yaw=cj["yaw"], elev=cj["elev"], W=W)
m = ids >= 0; ys, xs = np.nonzero(m)
crop = img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)).resize((A0[3] - A0[2] + 1, A0[1] - A0[0] + 1), Image.LANCZOS)
SC = 4; big = art.resize((art.width * SC, art.height * SC), Image.LANCZOS)
mod = Image.new("RGB", art.size, (255, 255, 255)); mod.paste(crop, (A0[2], A0[0]))
# hi-res model paste for the crops
cropb = img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)).resize(((A0[3] - A0[2] + 1) * SC, (A0[1] - A0[0] + 1) * SC), Image.LANCZOS)
modb = Image.new("RGB", big.size, (255, 255, 255)); modb.paste(cropb, (A0[2] * SC, A0[0] * SC))
box = (150 * SC, 180 * SC, 390 * SC, 330 * SC)
a = big.crop(box); b = modb.crop(box); c = Image.blend(a, b, 0.5)
out = Image.new("RGB", (a.width, a.height * 3), "white"); out.paste(a, (0, 0)); out.paste(b, (0, a.height)); out.paste(c, (0, 2 * a.height))
out.save(sys.argv[2]); mod.save(sys.argv[2].replace(".png", "_full.png")); print("ok")
