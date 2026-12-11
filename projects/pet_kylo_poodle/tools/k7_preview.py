"""Kylo review sheets in filament colours on a plain studio background: hero front on the base, 4-side turnaround
(one locked lens), face close-ups at yaw 0/+-35/+-60/90, art next to the model.  -> renders/kylo_*.png/jpg"""
import sys, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/tools"); import rv
from PIL import Image, ImageDraw, ImageFont
import os
COAT = os.environ.get("KYLO_COAT", "#8D4931"); TAG = os.environ.get("KYLO_TAG", "")   # owner 2026-12-11: orange option for the customer
HEX = [COAT, "#141416", "#F4F4F4"]
d = np.load("work/kylo_final.npz"); b = np.load("base/assembled.npz")
off = b["fig_off"]
Vs = [d["v"] + off, b["bv"], b["pv"]]; Fs = [d["f"], b["bf"], b["pf"]]
Ls = [d["l"].astype(np.int16), np.full(len(b["bf"]), 1, np.int16), np.where(b["pl"] == 1, 2, 1).astype(np.int16)]
V = []; F = []; n = 0
for v, f in zip(Vs, Fs): V.append(v); F.append(f + n); n += len(v)
V = np.vstack(V); F = np.vstack(F); L = np.concatenate(Ls)
lk = rv.Look(V, F, L, HEX)
lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; half = (hi[2] - lo[2]) * 0.56
hero = lk.shot(c, half, yaw=0, elev=0, W=1400, mode="lit", Hh=1700)[0]; hero.save(f"renders/kylo_hero_front{TAG}.png")
tiles = [lk.shot(c, half, yaw=y, elev=0, W=800, mode="lit", Hh=1000)[0] for y in (0, 90, 180, -90)]
t = Image.new("RGB", (3200, 1000), "white"); [t.paste(im, (800 * i, 0)) for i, im in enumerate(tiles)]; t.save(f"renders/kylo_turnaround{TAG}.png")
fc = np.array([4.0, 0, 92.0]) + off
faces = [lk.shot(fc, 22.0, yaw=y, elev=0, W=700, mode="lit")[0] for y in (0, -35, 35, -60, 60, 90)]
s = Image.new("RGB", (2100, 1400), "white"); [s.paste(im, (700 * (i % 3), 700 * (i // 3))) for i, im in enumerate(faces)]; s.save(f"renders/kylo_face_closeups{TAG}.png")
art = Image.open("approved/kylo_order_art.png").convert("RGB")
m = lk.shot(c, half, yaw=-15, elev=8, W=900, mode="lit", Hh=1200)[0]
art = art.resize((int(art.width * 1200 / art.height), 1200), Image.LANCZOS)
cmp_ = Image.new("RGB", (art.width + 940, 1290), "white"); cmp_.paste(art, (0, 90)); cmp_.paste(m, (art.width + 40, 90))
dr = ImageDraw.Draw(cmp_); fn = ImageFont.truetype("arial.ttf", 44)
dr.text((20, 20), "Art", fill="black", font=fn); dr.text((art.width + 60, 20), "Model (filament colours)", fill="black", font=fn)
cmp_.save(f"renders/kylo_art_vs_model{TAG}.jpg", quality=92); print("ok")
