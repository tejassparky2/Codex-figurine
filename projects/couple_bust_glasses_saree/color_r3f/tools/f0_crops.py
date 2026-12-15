"""r3f helper: crop a trace sheet with pixel rulers (measure clay corners).  usage: f0_crops.py TRACE.png OUT.png x0,y0,x1,y1 ..."""
import sys
from PIL import Image, ImageDraw
im = Image.open(sys.argv[1]).convert("RGB"); outs = []
for b in sys.argv[3:]:
    x0, y0, x1, y1 = (int(t) for t in b.split(","))
    c = im.crop((x0, y0, x1, y1)).copy(); d = ImageDraw.Draw(c)
    for x in range(x0 - x0 % 50 + 50, x1, 50):
        d.line([(x - x0, 0), (x - x0, 8)], fill=(255, 0, 0)); d.text((x - x0 + 1, 9), str(x), fill=(255, 0, 0))
    for y in range(y0 - y0 % 50 + 50, y1, 50):
        d.line([(0, y - y0), (8, y - y0)], fill=(255, 0, 0)); d.text((9, y - y0 - 5), str(y), fill=(255, 0, 0))
    outs.append(c.resize((c.width * 2, c.height * 2)))
g = Image.new("RGB", (sum(o.width for o in outs), max(o.height for o in outs)), "white"); x = 0
for o in outs:
    g.paste(o, (x, 0)); x += o.width
g.save(sys.argv[2])
