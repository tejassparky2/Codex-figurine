"""Customer sheet: the elf with wand option 1 (A19, Tripo sculpt) and option 2 (A17z, designed), same camera, light and
filament colours (silk gold metallic), front hero + art angle.  -> renders/customer_wand_options.jpg + per-option PNGs."""
import sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image, ImageDraw, ImageFont
fz = np.load("figure_a18l.npz"); FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
def staff_parts(path):
    s = np.load(path)
    if "A_v" in s.files: return [(s[p + "_v"], s[p + "_f"], s[p + "_l"].astype(np.int16)) for p in "AB"]
    return [(s["v"], s["f"], s["l"].astype(np.int16))]
shots = {}
for key, path in (("1", "staff_a19b.npz"), ("2", "staff_a17z.npz")):
    Vs, Fs, Ls, n = [fz["v"]], [fz["f"]], [FL], len(fz["v"])
    for V, F, L in staff_parts(path):
        Vs.append(V); Fs.append(F + n); Ls.append(L); n += len(V)
    AV, AF, AL = np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls)
    lk = rv.Look(AV, AF, AL)
    c = np.array([-3.0, 0.0, 79.5]); half = 82.0          # same frame for both options
    for yw, nm in ((0, "front"), (-20, "angle")):
        im = lk.shot(c, half, yaw=yw, elev=0, W=1000, mode="lit", Hh=1700)[0]
        im.save(f"renders/customer_wand{key}_{nm}.png"); shots[(key, nm)] = im
fn = ImageFont.truetype("arial.ttf", 46); fs = ImageFont.truetype("arial.ttf", 30)
W, H = 1000, 1700; s = Image.new("RGB", (4 * W + 60, H + 110), (240, 240, 241)); d = ImageDraw.Draw(s)
x = 0
for key, title in (("1", "Option 1"), ("2", "Option 2")):
    d.text((x + 20, 20), title, fill="black", font=fn)
    for nm in ("front", "angle"):
        s.paste(shots[(key, nm)], (x, 100)); x += W
    x += 60
s.save("renders/customer_wand_options.jpg", quality=92); print("ok")
