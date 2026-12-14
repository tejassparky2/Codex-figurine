"""s8: owner review renders r1 (renders only: no export, no slice). LIT filament colours (Rust Copper skin, Silk Gold as
#D4AF37), the renderer's plain light background, no props.
  r1_hero.jpg        straight FRONT, assembled (saint + serpent + pot + seat-base in place)
  r1_turnaround.jpg  front / right / back / left, ONE locked lens
  r1_art_vs_model.jpg art | hero
  r1_face.jpg        face close-ups yaw 0 / +35 / -35 (colour | grey clay)
  r1_part_<p>.jpg    one sheet per part: lit at 0/90/180/270 + grey, glue faces magenta
usage: s8_renders.py [prefix=clean] [tag=r1] [parts=serpent,pot,saint,base]
  r2: s8_renders.py r2final r2 serpent,pot,saint   (owner: no separate base, the plinth is on the saint)"""
import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
from PIL import Image
rv.GREY = 7
pre = sys.argv[1] if len(sys.argv) > 1 else "clean"; OUT = "../renders/"
TAG = sys.argv[2] if len(sys.argv) > 2 else "r1"
P = sys.argv[3].split(",") if len(sys.argv) > 3 else ["serpent", "pot", "saint", "base"]
def load(p):
    try: z = np.load(f"{pre}_{p}.npz" if not (pre == "clean" and p == "saint") else "fix_saint.npz"); L = z["l"]
    except FileNotFoundError: z = np.load(f"lab_{p}.npz"); L = z["l"]
    cap = z["cap"] if "cap" in z.files else np.load(f"lab_{p}.npz")["cap"]
    return z["v"], z["f"].astype(np.int64), L.astype(np.int16), cap
D = {p: load(p) for p in P}
Vs, Fs, Ls = [], [], []; off = 0
for p in P:
    V, F, L, _ = D[p]; Vs.append(V); Fs.append(F + off); Ls.append(L); off += len(V)
V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
hero, _ = lk.shot(ctr, half, 0, 0, 1100, mode="lit", Hh=1300); hero.save(OUT + f"{TAG}_hero.jpg", quality=93)
t = rv.turnaround(lk, yaws=(0, 90, 180, 270), W=600, Hh=860, mode="lit", centre=ctr, half=half, title=f"{TAG} ")
t.save(OUT + f"{TAG}_turnaround.jpg", quality=93)
art = Image.open("../approved/saint_optionA_pot.png").convert("RGB")
a = art.resize((int(art.size[0] * hero.size[1] / art.size[1]), hero.size[1]))
im = Image.new("RGB", (a.size[0] + hero.size[0], hero.size[1]), "white"); im.paste(a, (0, 0)); im.paste(hero, (a.size[0], 0))
rv.label(im, f"approved art | model {TAG} at 150 mm, filament colours (lit)"); im.save(OUT + f"{TAG}_art_vs_model.jpg", quality=93)
hc = np.array([0.2, -6, 114.0]); tiles = []
for y in (0, 35, -35):
    tiles.append(rv.label(lk.shot(hc, 11.5, y, 0, 560, mode="lit")[0], f"colour yaw{y:+d}"))
for y in (0, 35, -35):
    tiles.append(rv.label(lk.shot(hc, 11.5, y, 0, 560, mode="grey")[0], f"grey clay yaw{y:+d}"))
fc = art.crop((int(art.size[0] * 0.38), int(art.size[1] * 0.15), int(art.size[0] * 0.62), int(art.size[1] * 0.38))).resize((560, 560))
tiles = tiles[:3] + [rv.label(fc, "art")] + tiles[3:] + [Image.new("RGB", (560, 560), "white")]
rv.grid(tiles, 4).save(OUT + f"{TAG}_face.jpg", quality=93)
HX = list(pal.PREVIEW_HEX); 
for p in P:
    V, F, L, cap = D[p]
    L2 = L.copy(); L2[cap] = 9
    k = rv.Look(V, F, L2, HX)
    lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; h = float(max(hi[2] - lo[2], max(hi[0] - lo[0], hi[1] - lo[1]) * 520 / 420)) / 2 * 1.08
    tiles = [rv.label(k.shot(c, h, y, 0, 420, mode="lit", Hh=520)[0], f"{p} lit y{y}") for y in (0, 90, 180, 270)]
    tiles += [rv.label(k.shot(c, h, y, 0, 420, mode="grey", Hh=520)[0], f"{p} grey y{y}") for y in (0, 90, 180, 270)]
    rv.grid(tiles, 4).save(OUT + f"{TAG}_part_{p}.jpg", quality=92)
print(f"wrote {TAG}_hero, _turnaround, _art_vs_model, _face, _part_*")
