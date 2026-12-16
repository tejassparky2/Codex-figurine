"""customer 4-side sheet of the final glued saint (run in work/)"""
import sys, numpy as np
sys.path[:0] = [".", "tools", "../../../../scripts"]; import rv, pal
from PIL import Image, ImageDraw, ImageFont
rv.GREY = 7; V, F, L, o = [], [], [], 0
for p in ("gluesim/m_saint.npz", "tseg2/f_cobra.npz", "gluesim/g_pot.npz"):
    z = np.load(p); V.append(z["v"].astype(float)); F.append(z["f"].astype(np.int64) + o); L.append(z["l"].astype(np.int64)); o += len(z["v"])
V, F, L = np.vstack(V), np.vstack(F), np.concatenate(L); lk = rv.Look(V, F, L, pal.PREVIEW_HEX); lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; half = (hi[2] - lo[2]) / 2 * 1.06
W, H, S = 1100, 1300, 2; ft = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 46); ims = []
for n, y in (("Front", 0), ("Right", 90), ("Back", 180), ("Left", 270)):
    im = lk.shot(c, half, y, 0, W * S, mode="lit", Hh=H * S)[0].convert("RGB").resize((W, H), Image.LANCZOS); im.save(f"../renders/customer_{n.lower()}.png"); ims.append((n, im))
bg = ims[0][1].getpixel((3, 3)); sh = Image.new("RGB", (2 * W, 2 * (H + 80)), bg); d = ImageDraw.Draw(sh)
for i, (n, im) in enumerate(ims): x, y = i % 2 * W, i // 2 * (H + 80); sh.paste(im, (x, y)); d.text((x + W / 2, y + H + 30), n, font=ft, fill=(60, 60, 60), anchor="mm")
sh.save("../renders/customer_4sides.jpg", quality=94); print(sh.size, bg)
