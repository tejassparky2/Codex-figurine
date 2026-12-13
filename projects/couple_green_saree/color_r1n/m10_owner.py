"""m_owner_circles.jpg: the owner's hero crop (li, with his circles) | same crop of the li hero | same crop of the m hero,
circles redrawn on both (crop found by multi-scale template matching of the owner's picture in the li hero)."""
import numpy as np, cv2
from PIL import Image, ImageDraw
import m_common as mc
own = cv2.imread(str(mc.JOBD / "color_r1m" / "owner_circles_li_hero.jpg"))
li = cv2.imread(str(mc.JOBD / "color_r1k/renders/li_hero_studio_apricot_gold.png"))
mm = cv2.imread(str(mc.REN / "n_hero_studio_apricot_gold.png"))
# circles = strong red strokes in the owner's picture
hsv = cv2.cvtColor(own, cv2.COLOR_BGR2HSV)
red = (((hsv[..., 0] < 8) | (hsv[..., 0] > 172)) & (hsv[..., 1] > 120) & (hsv[..., 2] > 80)).astype(np.uint8)
gray_o = cv2.cvtColor(own, cv2.COLOR_BGR2GRAY).astype(np.float32)
mask = (cv2.dilate(red, np.ones((9, 9), np.uint8)) == 0).astype(np.float32)
best = None
for s in np.linspace(0.4, 1.2, 81):
    w, h = int(own.shape[1] * s), int(own.shape[0] * s)
    if w > li.shape[1] or h > li.shape[0]:
        continue
    to = cv2.resize(gray_o, (w, h)); tm = cv2.resize(mask, (w, h))
    r = cv2.matchTemplate(cv2.cvtColor(li, cv2.COLOR_BGR2GRAY).astype(np.float32), to, cv2.TM_CCORR_NORMED, mask=tm)
    _, mv, _, ml = cv2.minMaxLoc(r)
    if best is None or mv > best[0]:
        best = (mv, s, ml)
mv, s, (x0, y0) = best
print("match", round(mv, 4), "scale", round(s, 3), "at", x0, y0)
w, h = int(own.shape[1] * s), int(own.shape[0] * s)
redb = cv2.resize(red, (w, h), interpolation=cv2.INTER_NEAREST) > 0
tiles = []
for img, name in ((cv2.resize(own, (w, h)), "owner (li hero + circles)"), (li[y0:y0 + h, x0:x0 + w].copy(), "li (before)"), (mm[y0:y0 + h, x0:x0 + w].copy(), "r1n (after)")):
    if name != "owner (li hero + circles)":
        img[redb] = (0.5 * img[redb] + 0.5 * np.array([40, 40, 220])).astype(np.uint8)
    im = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 260, 22), fill=(255, 255, 255)); d.text((6, 5), name, fill=(200, 0, 0))
    tiles.append(im)
out = Image.new("RGB", (w * 3, h), (255, 255, 255))
for i, t in enumerate(tiles):
    out.paste(t, (i * w, 0))
out.save(mc.REN / "n_owner_circles.jpg", quality=90)
# full hero side by side too
hl = Image.open(mc.JOBD / "color_r1k/renders/li_hero_studio_apricot_gold.png").convert("RGB"); hm = Image.open(mc.REN / "n_hero_studio_apricot_gold.png").convert("RGB")
o2 = Image.new("RGB", (3200, 2000)); o2.paste(hl, (0, 0)); o2.paste(hm, (1600, 0)); o2.resize((1600, 1000)).save(mc.REN / "n_hero_li_vs_n.jpg", quality=88)
