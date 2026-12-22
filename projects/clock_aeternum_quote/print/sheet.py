"""owner sheet: approved render | printable version (same view), hands apart, side, back"""
from PIL import Image, ImageDraw, ImageFont
F = lambda s: ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", s); W = 1000
def tile(p, t, crop=None):
    im = Image.open(p).convert("RGB"); im = im.crop(crop) if crop else im; im = im.resize((W, W), Image.LANCZOS); c = Image.new("RGB", (W, W + 70), "white"); c.paste(im, (0, 70)); ImageDraw.Draw(c).text((24, 12), t, fill=(20, 20, 20), font=F(38)); return c
T = [tile("../../_new_orders/order_47/render_1.jpg", "Approved picture"), tile("pics/e_ang.png", "Print version (slicer colours)"), tile("pics/e_front.png", "Print version, front"), tile("pics/o_ang.png", "Only the hands are glued (1 piece)")]
S = Image.new("RGB", (2 * W + 20, 2 * (W + 70) + 20), "white"); [S.paste(t, ((i % 2) * (W + 20), (i // 2) * (W + 90))) for i, t in enumerate(T)]; S.save("pics/Clock-print-version.jpg", quality=90); print(S.size)
