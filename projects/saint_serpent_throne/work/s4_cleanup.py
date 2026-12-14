"""s4: ONE shared colour cleanup (scripts/colour_cleanup.py, specks < 0.5 mm2, < 1.0 mm2 in the face box, eye boxes
protected) + autocheck (report only, never --fix) per coloured part. out: work/clean_<part>.npz, *.autocheck.json"""
import sys, json, subprocess
import numpy as np
py = sys.executable; R = "../../../scripts/"
json.dump({"palette": ["#8D4931", "#F9A800", "#BB1D11", "#F4F4F2", "#141416", "#D4AF37", "#4C2C21"]}, open("palette.json", "w"))
for part in sys.argv[1:] or ["saint", "serpent"]:
    z = np.load(f"lab_{part}.npz"); c = z["v"][z["f"]].mean(1)
    cfg = {"_doc": f"saint_serpent_throne {part} (s4_cleanup.py). Labels 0 skin 1 orange 2 red 3 white 4 black 5 gold 6 brown; 150 mm, front -Y.",
           "n_labels": 7, "protect_boxes": [[-8.5, 0.6, 114.5, 121.5], [-0.1, 9.0, 114.5, 121.5]] if part == "saint" else [],
           "specks": {"mm2": 0.5, "face_mm2": 1.0, "face_boxes": [[-14, 14, 95, 131]] if part == "saint" else []}}
    json.dump(cfg, open(f"cleanup_{part}.json", "w"), indent=1)
    np.save(f"person_{part}.npy", np.zeros(len(z["f"]), np.int8))
    np.savez(f"in_{part}.npz", v=z["v"], f=z["f"], l=z["l"])
    eye = (np.abs(c[:, 0]) < 9.5) & (c[:, 2] > 113) & (c[:, 2] < 123) & (c[:, 1] < -3) if part == "saint" else np.zeros(len(c), bool)
    np.save(f"protect_{part}.npy", eye)
    r = subprocess.run([py, R + "colour_cleanup.py", f"in_{part}.npz", f"clean_{part}.npz", "--config", f"cleanup_{part}.json",
                        "--person", f"person_{part}.npy"], capture_output=True, text=True)
    print(part, "cleanup:", r.stdout[-1500:], r.stderr[-800:], flush=True)
    r = subprocess.run([py, R + "autocheck.py", f"clean_{part}.npz", "--palette", "palette.json", "--protect", f"protect_{part}.npy",
                        "--report", f"clean_{part}.autocheck.json", "--sheet", f"autocheck_{part}"], capture_output=True, text=True)
    print(part, "autocheck:", r.stdout[-2500:], r.stderr[-800:], flush=True)
