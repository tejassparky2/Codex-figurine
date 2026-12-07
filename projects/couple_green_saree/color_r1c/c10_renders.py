"""r1c final renders per person, in filament colours, working frame (turn undone):
  renders/r1c_turn_WHO.png   4-side turnaround (front/right/back/left, one locked lens), flat filament colours
  renders/r1c_hands_WHO.png  hands (color_r1/work/hand_picks.json) grey + flat at face yaw 0/+-40
  renders/r1c_face_WHO.png   c3_look.py face (yaw 0/+-35/+-60/+-90, above/below, bride nath)
usage: c10_renders.py groom.npz bride.npz"""
import sys, json, math, subprocess
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "color_r1"))
import rv

FACE_YAW = {"groom": -16.4, "bride": 12.7}
TURN = {"groom": -75.0, "bride": -30.0}
HANDS = {"groom": "him", "bride": "her"}
out = H / "renders"; out.mkdir(exist_ok=True)
picks = json.load(open(H.parent / "color_r1/work/hand_picks.json"))
for who, path in (("groom", sys.argv[1]), ("bride", sys.argv[2])):
    z = np.load(path); t = math.radians(TURN[who]); c, s = math.cos(t), math.sin(t)
    R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    V = z["v"].astype(float) @ R.T + [0, 0, 1.0]
    lk = rv.Look(V, z["f"], z["l"])
    fy = FACE_YAW[who]
    rv.turnaround(lk, yaws=(fy, fy + 90, fy + 180, fy + 270), title=f"{who} ").save(out / f"r1c_turn_{who}.png")
    hp = np.asarray(picks[HANDS[who]]).mean(0)
    tiles = []
    for dy in (0, 40, -40):
        for mode in ("grey", "flat"):
            tiles.append(rv.label(lk.shot(hp, 7.0, fy + dy, 0, 360, mode=mode)[0], f"{who} hands {mode} y{dy:+d}"))
    rv.grid(tiles, 6).save(out / f"r1c_hands_{who}.png")
    del lk
    subprocess.run([sys.executable, str(H / "c3_look.py"), "face", path, str(TURN[who]), who,
                    str(out / f"r1c_face_{who}.png")], check=False)
    print("wrote", who)
