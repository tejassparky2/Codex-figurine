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
SET = {"wall_generator": "arachne", "detect_thin_wall": "1", "wall_loops": "3"}   # 3 walls: owner 2026-12-18
src, dst, work, cols = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), [a for a in sys.argv[4:] if "=" not in a]
SET.update(a.strip().split("=", 1) for a in sys.argv[4:] if "=" in a)     # strip: a stray Windows line end once turned enable_support=1 off without a word (2026-12-22)
if SET["wall_generator"] == "classic" and not any(a.strip().startswith("detect_thin_wall=") for a in sys.argv[4:]):
    SET["detect_thin_wall"] = "0"     # figures: thin walls are for base LETTERS (Arachne) only.  Groom on the A1 2026-12-22: 491 wall scraps on his head instead of 289, dots at the irises, frayed glasses
work.mkdir(parents=True, exist_ok=True)
for n in ("machine.json", "filament.json"):
    shutil.copy(PROF / n, work / n)
if len(cols) > 3:      # 4 colours: the prime tower grows past the plate edge at its default place; put it in the free strip behind the base
    SET.update(wipe_tower_x=["25"], wipe_tower_y=["205"])
p = json.load(open(PROF / "process.json")); p.update(SET); json.dump(p, open(work / "process.json", "w"), indent=2)
shutil.copy(src, work / "in.3mf")
fil = ";".join(["filament.json"] * len(cols))


def flush_mm3(a, b):
    """Purge volume a -> b, Bambu FlushVolCalculator rule (luminance rise ^0.7 x 560, fall x 80, hue/sat x 230, third side at
    120 deg).  Owner 2026-12-18: kurta plaque letters printed pink/grey: every slot was sliced as BLACK, so Bambu wrote a
    black->black matrix (152 mm3 = 45.8 mm, all 8 changes) and the top white layer came straight after red.
    Floors: 150 any change, 600 into a light colour (white letters are the visible face)."""
    import colorsys, math
    rgb = lambda h: [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    A, B = rgb(a), rgb(b)
    if A == B: return 0
    lum = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    la, lb = lum(A), lum(B)
    lf = (lb - la) ** 0.7 * 560 if lb >= la else (la - lb) * 80
    ha, sa, _ = colorsys.rgb_to_hsv(*A); hb, sb, _ = colorsys.rgb_to_hsv(*B)
    pa = (sa * math.cos(2 * math.pi * ha), sa * math.sin(2 * math.pi * ha)); pb = (sb * math.cos(2 * math.pi * hb), sb * math.sin(2 * math.pi * hb))
    hf = 230 * min(1.0, math.dist(pa, pb))
    v = math.sqrt(lf * lf + hf * hf + lf * hf)          # c^2 = a^2 + b^2 - 2ab cos 120
    v = max(v, 150)
    if lb > 0.8: v = max(v, 600)
    if la < 0.12 and lb > 0.15: v = max(v, 1000)     # black -> any colour: at 374 mm3 the red waste bits were still BROWN almost to the end and the plaque heart printed brown (owner photos 2026-12-23)
    return int(min(v, 1000))


FLUSH = [str(flush_mm3(a, b)) for a in cols for b in cols]


def system_diff(proc):
    """Keys of our process that differ from Bambu's system preset it inherits.  Bambu Studio RESETS every key that is not
    listed in different_settings_to_system when it opens the project (owner 2026-12-18 saw 2 walls in a 3-wall file;
    infill 10 % crosshatch fell back to 15 % grid too)."""
    pdir = Path(BAMBU).parent / "resources" / "profiles" / "BBL" / "process"
    def load(n):
        d = json.load(open(pdir / f"{n}.json", encoding="utf8")); b = load(d["inherits"]) if d.get("inherits") else {}
        b.update(d); return b
    try: s = load(proc["inherits"])
    except Exception as e: print("WARN no system preset to compare:", e); return set()
    skip = {"name", "inherits", "from", "setting_id", "instantiation", "print_settings_id", "version", "type", "compatible_printers", "is_custom_defined"}
    return {k for k, v in proc.items() if k not in skip and k in s and s[k] != v}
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
            c = json.loads(b); c["filament_colour"] = cols; c.update(SET); c["flush_volumes_matrix"] = FLUSH; c["flush_multiplier"] = ["1"]
            d = c["different_settings_to_system"]; k = set(filter(None, d[0].split(";"))) | set(SET) | {"layer_height"} | system_diff(p)
            d[0] = ";".join(sorted(k)); b = json.dumps(c, indent=4).encode()
        zo.writestr(it, b)
shutil.copy(dst, work / "deliver.3mf")
res, pl = run(["deliver.3mf"], "re")
print(f"{dst.name}: {res['error_string']} warning {pl.get('warning_message')!r} layer {res['layer_height']:.2f} "
      f"{pl['total_predication'] / 60:.0f} min, filaments {[(f['id'], round(f['total_used_g'], 1)) for f in pl['filaments']]}")
import re
fl = sorted({float(x) for x in re.findall(r"^M620\.10 A1 \S+ L([\d.]+)", (work / "re" / "plate_1.gcode").read_text(errors="ignore"), re.M)})
print(f"flush matrix mm3 {FLUSH}; purge lengths in the G-code (mm): {fl}")
if len(cols) > 1 and fl and max(fl) < 100:
    sys.exit("FAIL: the G-code still purges < 100 mm at every change: flush matrix not applied")
