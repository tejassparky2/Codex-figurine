"""12-panel close-up leak audit. usage: python audit.py mesh.npz rgb.npy out.png"""
import sys, subprocess, os
from PIL import Image, ImageDraw
mesh, rgb, out = sys.argv[1:4]
P = [('his face', -15, -30, 136, 9, 0), ('her face', 9, -30, 125, 9, 0), ('collar tie nametag', -14, -30, 108, 11, 0),
     ('his R shoulder', -30, -25, 116, 8, -35), ('shoulders back', -14, 30, 116, 16, 180), ('her neckline stethoscope', 9, -30, 106, 12, 0),
     ('his pocket hand', -30, -25, 79, 8, -25), ('her pocket hand', 22, -30, 82, 9, 10), ('his head right side', -15, 0, 135, 11, 90),
     ('his head left side', -15, 0, 135, 11, -90), ('hem ankles shoes', 10, -30, 10, 13, 0), ('back arm/hand', -18, 30, 96, 14, 180)]
ims = []
for i, (nm, x, y, z, h, yaw) in enumerate(P):
    fn = f'_a{i}.png'; ppm = 400 / (2 * h)
    subprocess.run([sys.executable, "zoomrgb.py", rgb, fn, str(x), str(y), str(z), str(h), str(yaw), str(ppm)], env={**os.environ, 'MESH': mesh}, check=True)
    im = Image.open(fn).resize((400, 400)); ImageDraw.Draw(im).text((6, 4), f'{i+1}. {nm}', fill=(200, 0, 160)); ims.append(im); os.remove(fn)
sheet = Image.new('RGB', (1600, 1200), 'white')
for i, im in enumerate(ims): sheet.paste(im, ((i % 4) * 400, (i // 4) * 400))
sheet.save(out)
