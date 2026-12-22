"""color_r1 review renders from the FINAL parts (filament colours, lit, plain sweep):
  r1_<who>_turnaround.png   front / right / back / left of each part + the art
  r1_<who>_face.png         art crop | grey | colour at yaw 0 / +-35 / +-60 / +-90 of the head's own face-on yaw
  r1_hands.png              his hand on her arm, his hand on her far shoulder, her hand on his shoulder, her clasped
                            hands, at 0 / +-35 / +-60 / +-90 / 180
  r1_nath.png               nath close-ups + the customer photo crop
Parts are in the part frame (soles cut): each part is matched to the working frame by its max corner.
usage: renders_r1.py parts_dir whole.npz out_dir"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
from PIL import Image

C = "projects/couple_green_saree/color_r1/"
pdir, whole, out = sys.argv[1:4]
PFX = sys.argv[4] if len(sys.argv) > 4 else "r1"      # r1b: renders_r1.py DIR whole.npz out r1b
zw = np.load(whole); Vw = zw["v"].astype(float); Fw = zw["f"].astype(np.int64); Pw = zw["person"]
fr = json.load(open(C + "work/frames.json"))
art = Image.open("projects/couple_green_saree/approved/couple_green_saree_v2.png").convert("RGB")
CROP = {"groom": (228, 20, 318, 140), "bride": (352, 62, 436, 174)}
FACE_YAW = {"groom": -16.4, "bride": 12.7}
parts = {}
for k, who in enumerate(("groom", "bride")):
    z = np.load(f"{pdir}/{who}.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    off = V.max(0) - Vw[np.unique(Fw[Pw == k])].max(0)
    V = V - off                                     # back into the working frame
    print(f"{who}: part offset {np.round(off, 3).tolist()}")
    parts[who] = (V, F, L)
    lk = rv.Look(V, F, L)
    yaw0 = 0.0
    t = rv.turnaround(lk, yaws=(0, 90, 180, 270), W=520, Hh=1000, mode="lit", title=f"{who} {PFX} ")
    a = art.resize((int(art.size[0] * t.size[1] / art.size[1]), t.size[1]))
    im = Image.new("RGB", (t.size[0] + a.size[0], t.size[1]), "white"); im.paste(a, (0, 0)); im.paste(t, (a.size[0], 0))
    im.save(f"{out}/{PFX}_{who}_turnaround.png")
    h = fr[who]; p = np.asarray(h["origin"]) + np.asarray(h["up"]) * -1.5
    cw = CROP[who]
    tiles = [rv.label(art.crop(cw).resize((300, int(300 * (cw[3] - cw[1]) / (cw[2] - cw[0])))), "art")]
    for dy in (0, 35, -35, 60, -60, 90, -90):
        y = FACE_YAW[who] + dy
        tiles.append(rv.label(lk.shot(p, 7, y, 0, 300, mode="grey")[0], f"grey {dy:+d}"))
        tiles.append(rv.label(lk.shot(p, 7, y, 0, 300, mode="lit")[0], f"{who} {dy:+d}"))
    rv.grid(tiles, 5).save(f"{out}/{PFX}_{who}_face.png")
    if who == "bride":
        B = fr["bride"]; o, R, U = (np.asarray(B[q], float) for q in ("origin", "right", "up"))
        pn = o + U * -3.4 + R * 1.6
        tl = []
        for yaw, el in ((12.7, 0), (47.7, 0), (-22.3, 0), (72.7, 0), (12.7, -35), (12.7, 35)):
            tl.append(rv.label(lk.shot(pn, 4, yaw, el, 360, mode="lit")[0], f"nath yaw {yaw - 12.7:+.0f} el {el}"))
            tl.append(rv.label(lk.shot(pn, 4, yaw, el, 360, mode="grey")[0], "grey"))
        ph = Image.open(C + "work/cust_nose.png").convert("RGB").resize((360, 360))
        tl.append(rv.label(ph, "customer photo"))
        rv.grid(tl, 4).save(f"{out}/{PFX}_nath.png")
# hands: render the two parts together (whole frame)
V = np.concatenate([parts["groom"][0], parts["bride"][0]])
F = np.concatenate([parts["groom"][1], parts["bride"][1] + len(parts["groom"][0])])
L = np.concatenate([parts["groom"][2], parts["bride"][2]])
lk = rv.Look(V, F, L)
tiles = []
for nm, p, half in (("his hand on her arm", (-4, -14, 135), 10), ("his hand, her far shoulder", (30, 16, 153), 10),
                    ("her hand on his shoulder", (-22, -2, 160), 10), ("her clasped hands", (12, -14, 108), 12)):
    for y in (0, 35, -35, 60, -60, 90, -90, 180):
        tiles.append(rv.label(lk.shot(p, half, y, 0, 260, mode="lit")[0], f"{nm} y{y}"))
rv.grid(tiles, 8).save(f"{out}/{PFX}_hands.png")
