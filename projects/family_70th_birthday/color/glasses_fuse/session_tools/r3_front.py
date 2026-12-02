import sys
import numpy as np
from PIL import Image
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
import raycam
SS = "C:/Users/tejas/AppData/Local/Temp/claude/593baead25c5560b/b1598c72-b507-4be4-be8a-88c75ece836f/scratchpad/ss/"
z = np.load(SS + "r3.npz"); V, F, L = z["v"], z["f"], z["l"]
HEX = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F"]
sc = raycam.scene_of(V, F)
img, _, _ = raycam.render(V, F, L, HEX, [0, 1, 0], [0, 0, 120], 90, 32, px=0.1, scene=sc)
Image.fromarray(img).save(SS + "r3_front.png"); print(img.shape)
