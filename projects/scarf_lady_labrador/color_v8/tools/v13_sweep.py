"""v13_sweep.py MESH OUTDIR TAG : zoom sweep, clay | paint pairs, every face part at 0 / +-35 (+-60 for temples), lit, 600 px each.
Sheets: OUTDIR/TAG_<part>.jpg (rows = angles, columns = clay | paint)."""
import sys, subprocess
from pathlib import Path
from PIL import Image
P = "C:/Users/tejas/.venvs/e3d/Scripts/python.exe"; R = "C:/Users/tejas/Documents/figurines"; J = R + "/projects/scarf_lady_labrador"
mesh, out, tag = sys.argv[1], Path(sys.argv[2]), sys.argv[3]; out.mkdir(parents=True, exist_ok=True)
PARTS = {"eyeR": ("-42,-31,-45,-30,117,126", (0, -35, 35)), "eyeL": ("-31,-19,-45,-30,119,129", (0, -35, 35)),
         "mouth": ("-38,-24,-50,-24,107,119", (0, -35, 35)), "hairtop": ("-44,-18,-50,-24,128,142", (0, -35, 35)),
         "templeR": ("-49,-34,-45,-15,106,136", (-35, -60)), "templeL": ("-28,-12,-45,-15,110,140", (35, 60))}
for nm, (box, yaws) in PARTS.items():
    shots = sum([["--shot", f"{nm}{i}:{y}:{box}"] for i, y in enumerate(yaws)], [])
    for mode in ("clay", "paint"):
        subprocess.run([P, R + "/scripts/quick_render.py", str(out / f"{tag}_{mode}"), mesh, "--pal", J + "/JOB.yaml", "--size", "600x600"] + shots + (["--clay"] if mode == "clay" else []),
                       check=True, capture_output=True)
    rows = []
    for i in range(len(yaws)):
        a = Image.open(out / f"{tag}_clay_{nm}{i}.png").convert("RGB"); b = Image.open(out / f"{tag}_paint_{nm}{i}.png").convert("RGB")
        r = Image.new("RGB", (1200, 600)); r.paste(a, (0, 0)); r.paste(b, (600, 0)); rows.append(r)
    o = Image.new("RGB", (1200, 600 * len(rows))); [o.paste(r, (0, i * 600)) for i, r in enumerate(rows)]; o.save(out / f"{tag}_{nm}.jpg", quality=85)
    print("wrote", out / f"{tag}_{nm}.jpg")
