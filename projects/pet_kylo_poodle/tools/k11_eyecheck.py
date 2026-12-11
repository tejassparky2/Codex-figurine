"""Eye close-ups: face frame 2-eye view, each eye zoomed, + art crop.  usage: k11_eyecheck.py final.npz out.png"""
import sys, json, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/tools"); import rv
from PIL import Image
d = np.load(sys.argv[1]); j = json.load(open("work/pixar_eyes.json"))
lk = rv.Look(d["v"], d["f"], d["l"].astype(np.int16), ["#8D4931", "#141416", "#F4F4F4"])
o = np.array(j["o"]); R = np.array(j["right"]); U = np.array(j["up"])
def at(n): c = j["eyes"][n]["c2"]; return o + R * c[0] + U * c[1]
a = lk.shot(o + U * -3, 15, yaw=-19, elev=9, W=900, mode="lit")[0]
art = Image.open("approved/kylo_order_art.png").convert("RGB").crop((150, 170, 390, 410)).resize((900, 900), Image.LANCZOS)
e1 = lk.shot(at("viewer_left"), 6.5, yaw=-19, elev=9, W=900, mode="lit")[0]
e2 = lk.shot(at("viewer_right"), 6.5, yaw=-19, elev=9, W=900, mode="lit")[0]
s = Image.new("RGB", (1800, 1800), "white"); s.paste(art, (0, 0)); s.paste(a, (900, 0)); s.paste(e1, (0, 900)); s.paste(e2, (900, 900)); s.save(sys.argv[2])
