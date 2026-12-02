"""One labelled strip of 4 renders, the client-approval format (white label bar, bold labels top-left).
python strip.py out.png "Bust - Front=a.png" "Bust - Bride side=b.png" ..."""
import sys
from PIL import Image, ImageDraw, ImageFont
out, items = sys.argv[1], [a.split('=', 1) for a in sys.argv[2:]]
ims = [Image.open(p).convert('RGB') for _, p in items]
H = max(i.height for i in ims); bar = int(H*0.045)
W = sum(i.width for i in ims); s = Image.new('RGB', (W, H+bar), 'white'); d = ImageDraw.Draw(s)
f = ImageFont.truetype('arialbd.ttf', int(bar*0.62)); x = 0
for (t, _), i in zip(items, ims):
    s.paste(i, (x, bar)); d.text((x+int(bar*0.4), int(bar*0.15)), t, fill='black', font=f); x += i.width
s.save(out); print(out, s.size)
