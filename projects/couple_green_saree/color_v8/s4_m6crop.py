"""color_v8 s4 as-printed check, step 0: head crops of stage 3 (work/final.npz) and stage 4 (work/final_s4.npz) with
the color_v8x crop box (common.crop) -> check/m6_s4/{s3,s4}_{groom,bride}.npz (then m6_export -> slice -> m6_gcode)."""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "color_v8x/lib"))
import common as C
for tag, src in (("s3", H / "work/final.npz"), ("s4", H / "work/final_s4.npz")):
    for who in ("groom", "bride"):
        d = C.crop(str(src), who, H / f"check/m6_s4/{tag}_{who}.npz"); print(tag, who, len(d["f"]))
