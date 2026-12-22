import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
from PIL import Image
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); eu = np.array(J["right"]); ev = np.array(J["up"]); en = np.array(J["normal"])
z = np.load("figure_a13.npz"); L = z["l"].astype(np.int16).copy(); L[L == 5] = 3
lk = rv.Look(z["v"], z["f"], L); cl = rv.Look(z["v"], z["f"], np.zeros(len(z["f"]), np.int16), hexes=["#B9B9B9"])
p = o + 8.2 * eu + (-2.5) * ev + 0.5 * en
t = [rv.label(cl.shot(p, 4.5, 0, 0, 720, mode="grey")[0], "clay grey"), rv.label(cl.shot(p, 4.5, 0, -30, 720, mode="lit")[0], "clay from below"), rv.label(lk.shot(p, 4.5, 0, 0, 720, mode="lit")[0], "A13")]
art = Image.open("renders/a3_art_eyes.png").convert("RGB"); W, H = art.size; t.append(rv.label(art.crop((W // 2, 0, W, H)).resize((720, 720 * H // (W // 2))), "art right half"))
rv.grid(t, 2).save("a6/a14_look_R.png"); print("ok")
