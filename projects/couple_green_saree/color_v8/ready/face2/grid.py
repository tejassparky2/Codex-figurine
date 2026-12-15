import sys
from PIL import Image
# grid.py IN.jpg OUT_PREFIX NTILES : split each tile into left/right halves -> per half a grid (2 columns)
im = Image.open(sys.argv[1]); n = int(sys.argv[3]); W, H = im.size; tw = (W - 6 * (n - 1)) // n
for hi, hn in enumerate(("L", "R")):
    tiles = [im.crop((i * (tw + 6) + hi * tw // 2, 0, i * (tw + 6) + (hi + 1) * tw // 2, H)) for i in range(n)]
    cols = 2; rows = (n + 1) // 2; w = tw // 2
    g = Image.new("RGB", (cols * w + 6, rows * H + 6 * (rows - 1)), (255, 255, 255))
    for k, t in enumerate(tiles):
        g.paste(t, ((k % cols) * (w + 6), (k // cols) * (H + 6)))
    g.save(f"{sys.argv[2]}_{hn}.jpg", quality=92); print(f"{sys.argv[2]}_{hn}.jpg", g.size)
