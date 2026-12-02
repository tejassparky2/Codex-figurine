"""Labelled 4-side strip from render_sheet.py output (one locked lens, so the views compare 1:1)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

pre = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "renders" / "family70"
views = [("front", "Front"), ("right", "Right side"), ("back", "Back"), ("left", "Left side")]
ims = [Image.open(f"{pre}_{v}.png").convert("RGB") for v, _ in views]


def crop_x(im, pad=40):
    """trim plain side margins (near-uniform columns) so narrow side views do not waste width."""
    g = im.convert("L")
    w, h = g.size
    ref = g.getpixel((2, h // 2))
    cols = [x for x in range(w) if max(abs(g.getpixel((x, y)) - ref) for y in range(0, h, 7)) > 18]
    if not cols:
        return im
    return im.crop((max(cols[0] - pad, 0), 0, min(cols[-1] + pad, w), h))


ims = [crop_x(i) for i in ims]
H = ims[0].height
try:
    font = ImageFont.truetype("arial.ttf", 44)
except OSError:
    font = ImageFont.load_default()
out = Image.new("RGB", (sum(i.width for i in ims), H + 80), "white")
x = 0
d = ImageDraw.Draw(out)
for im, (_, label) in zip(ims, views):
    out.paste(im, (x, 80))
    d.text((x + im.width // 2, 40), label, fill=(40, 40, 40), font=font, anchor="mm")
    x += im.width
out.save(f"{pre}_4sides.png")
print(f"{pre}_4sides.png", out.size)
