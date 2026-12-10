"""turn.py mesh.npz out.png [labels.npy] : 4-side turnaround (flat classes) + grey row"""
import sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import rv, lab
from PIL import Image
z = np.load(sys.argv[1]); V, F = z["v"], z["f"]
if len(sys.argv) > 3: L = np.load(sys.argv[3])
elif "l" in z.files: L = z["l"]
elif "rgb" in z.files and len(z["rgb"]) == len(F): L = lab.classes(z["rgb"].astype(np.float32))
else: L = lab.classes(lab.face_rgb(F, z["rgb"]))
lk = rv.Look(V, F, L)
a = rv.turnaround(lk, yaws=(0, 45, 90, 180, 270), W=420, Hh=900, mode="lit")
lk2 = rv.Look(V, F, np.full(len(F), 6, np.int16))
b = rv.turnaround(lk2, yaws=(0, 45, 90, 180, 270), W=420, Hh=900, mode="lit")
out = Image.new("RGB", (a.width, a.height * 2), (255, 255, 255)); out.paste(a, (0, 0)); out.paste(b, (0, a.height))
out.save(sys.argv[2]); print("wrote", sys.argv[2])
