"""one hand alone, seen from 8 sides: hand_view.py MESH.npz OUT.jpg x0,x1,y0,y1,z0,z1"""
import sys, subprocess, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
R = Path(__file__).resolve().parents[3]; z = np.load(sys.argv[1]); b = [float(q) for q in sys.argv[3].split(',')]; V, F, L = z['v'], z['f'], z['l']; C = V[F].mean(1)
m = (C[:, 0] > b[0]) & (C[:, 0] < b[1]) & (C[:, 1] > b[2]) & (C[:, 1] < b[3]) & (C[:, 2] > b[4]) & (C[:, 2] < b[5]) & (L == 0); o = Path(sys.argv[2]); t = o.with_suffix('.npz'); np.savez(t, v=V, f=F[m], l=L[m])
shots = []
for i in range(8): shots += ['--shot', f'v{i}:{i * 45 - 180}']
used = V[np.unique(F[m])]; np.savez(t, v=used, f=np.searchsorted(np.unique(F[m]), F[m]), l=L[m])
subprocess.run([sys.executable, str(R / 'scripts/quick_render.py'), str(o.with_suffix('')), str(t), '--clay', '--pal', str(R / 'projects/family_four_heart/JOB.yaml'), '--size', '480x480', *shots], check=True, stdout=subprocess.DEVNULL)
s = Image.new('RGB', (1920, 960))
for i in range(8): p = Image.open(f"{o.with_suffix('')}_v{i}.png").convert('RGB'); ImageDraw.Draw(p).text((8, 8), str(i * 45 - 180), fill='red'); s.paste(p, (i % 4 * 480, i // 4 * 480))
s.save(o, quality=90)
