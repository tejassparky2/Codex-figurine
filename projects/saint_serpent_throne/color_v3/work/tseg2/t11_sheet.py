"""tseg2: labelled assembly sheet from explode_raw.png + holes_raw.png -> ../../renders/tseg2_assembly.jpg"""
import json, numpy as np
from PIL import Image, ImageDraw, ImageFont
F = lambda s: ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", s); ex = Image.open("explode_raw.png").convert("RGB").crop((0, 150, 2200, 1300)); ho = Image.open("holes_raw.png").convert("RGB"); W = 2200
im = Image.new("RGB", (W, 110 + 1150 + 90 + 838 + 20), (247, 247, 247)); d = ImageDraw.Draw(im); im.paste(ex, (0, 110)); ho = ho.resize((2200, int(800 * 2200 / 2100))); y2 = 110 + 1150 + 90; im.paste(ho, (0, y2)); MG, BK, RD = (190, 0, 190), (20, 20, 20), (200, 20, 20)
d.text((30, 25), "How it goes together: pins first, then the saint straight back into the serpent, then the pot on top", font=F(40), fill=BK)
def arrow(a, b, col=RD, w=10):
    a, b = np.array(a, float), np.array(b, float); u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]]); d.line([tuple(a), tuple(b - u * 24)], fill=col, width=w); d.polygon([tuple(b), tuple(b - u * 34 + n * 19), tuple(b - u * 34 - n * 19)], fill=col)
def lab(xy, t, col=BK, s=30): d.text(xy, t, font=F(s), fill=col, stroke_width=4, stroke_fill=(247, 247, 247))
o = -40
arrow((985, 560), (800, 470)); lab((900, 575), "2. push straight back", RD)
lab((600, 490 + o), "pin C", MG); lab((200, 1000 + o), "pin A", MG) if False else None
lab((560, 480 + o + 20), "", MG); lab((350, 955), "pin A", MG); lab((1800, 590), "pin C", MG); lab((1650, 1095), "pin B", MG); lab((1225, 725), "pin D", MG) if False else lab((1290, 690), "pin D", MG)
arrow((1240, 480), (1325, 600)) if False else arrow((1190, 700), (1250, 790)); lab((1100, 500), "3. pot last, down", RD); lab((1100, 534), "along its pin", RD)
lab((1010, 168), "cyan = glue faces (hidden when closed)", (0, 130, 130)); lab((1010, 130), "pins: 9 mm of 1.75 mm filament, pink", MG)
k = 2200 / 2100; pins = json.load(open("pins.json")); z = {n: np.load(f"f_{n}.npz")["v"] for n in ("saint", "cobra")}; ce = {n: (v.min(0) + v.max(0)) / 2 for n, v in z.items()}
for j, n, s in ((0, "saint", -1), (1, "cobra", 1)):
    for p, t in zip(pins, "ABC"):
        x = (j * 700 + 350 + s * 5 * (p["at"][0] - ce[n][0])) * k; y = y2 + (400 - 5 * (p["at"][2] - ce[n][2])) * k; d.ellipse([x - 22, y - 22, x + 22, y + 22], outline=MG, width=6); lab((x + 26, y - 18), t, MG, 34)
x, y = 1570 * k, y2 + 535 * k; d.ellipse([x - 62, y - 50, x + 62, y + 50], outline=MG, width=6); lab((x + 66, y - 50), "D", MG, 34)
lab((60, y2 - 60), "saint, seen from behind"); lab((800, y2 - 60), "serpent + seat, seen from the front"); lab((1580, y2 - 60), "pot, from below"); im.save("../../renders/tseg2_assembly.jpg", quality=92)
