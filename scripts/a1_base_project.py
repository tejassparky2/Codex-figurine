"""U1 base 3MF -> Bambu A1 project (owner 2026-12-11: printed base letters "had small gap and didn't printed well").
Bambu CLI slice with the A1 base profiles (projects/pet_kylo_poodle/base/A1 jsons) + ARACHNE walls and thin-wall
detection (classic walls left 29 mm2 of slivers inside the letters of the elf plaque; Arachne 8.5, measured with
scripts/gcode_letter_gaps.py), filament colours patched, changed keys listed in different_settings_to_system, then a
re-slice of the delivered project on its own settings: warning_message must be empty.
Small 1-colour parts too (owner 2026-12-17: "anything with little and no color changes goes to A1"): add process keys as
key=value, e.g. enable_support=1 layer_height=0.16.
usage: a1_base_project.py in-U1.3mf out-A1.3mf WORKDIR HEX [HEX ...] [key=value ...]"""
import json, os, shutil, subprocess, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BAMBU = r"C:\Program Files\Bambu Studio\bambu-studio.exe"
PROF = ROOT / "projects" / "pet_kylo_poodle" / "base" / "A1"
SET = {"wall_generator": "arachne", "detect_thin_wall": "1"}
src, dst, work, cols = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), [a for a in sys.argv[4:] if "=" not in a]
SET.update(a.split("=", 1) for a in sys.argv[4:] if "=" in a)
work.mkdir(parents=True, exist_ok=True)
for n in ("machine.json", "filament.json"):
    shutil.copy(PROF / n, work / n)
if len(cols) > 3:      # 4 colours: the prime tower grows past the plate edge at its default place; put it in the free strip behind the base
    SET.update(wipe_tower_x=["25"], wipe_tower_y=["205"])
p = json.load(open(PROF / "process.json")); p.update(SET); json.dump(p, open(work / "process.json", "w"), indent=2)
shutil.copy(src, work / "in.3mf")
fil = ";".join(["filament.json"] * len(cols))
def run(args, out):
    (work / out).mkdir(exist_ok=True)
    r = subprocess.run([BAMBU, "--slice", "0", "--outputdir", out] + args, cwd=work, capture_output=True, text=True, timeout=1500)
    res = json.load(open(work / out / "result.json")); pl = res["sliced_plates"][0]
    return res, pl
res, pl = run(["--export-3mf", "sliced.3mf", "--load-settings", "machine.json;process.json", "--load-filaments", fil, "in.3mf"], "out")
zi = zipfile.ZipFile(work / "out" / "sliced.3mf")
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        if it.filename.endswith((".gcode", ".md5")):
            continue
        b = zi.read(it.filename)
        if it.filename == "Metadata/project_settings.config":
            c = json.loads(b); c["filament_colour"] = cols; c.update(SET)
            d = c["different_settings_to_system"]; k = set(filter(None, d[0].split(";"))) | set(SET) | {"layer_height"}
            d[0] = ";".join(sorted(k)); b = json.dumps(c, indent=4).encode()
        zo.writestr(it, b)
shutil.copy(dst, work / "deliver.3mf")
res, pl = run(["deliver.3mf"], "re")
print(f"{dst.name}: {res['error_string']} warning {pl.get('warning_message')!r} layer {res['layer_height']:.2f} "
      f"{pl['total_predication'] / 60:.0f} min, filaments {[(f['id'], round(f['total_used_g'], 1)) for f in pl['filaments']]}")
