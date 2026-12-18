"""A1 project 3MF: try process settings that should not change the print's look and report the Bambu time for each
(owner 2026-12-19: "see can we reduce that a1 print time with any settings but not effecting quality").
usage: a1_speed_test.py in-A1.3mf WORKDIR NAME:key=value[|key=value...] ...    (NAME 'base' = re-slice as is)
Prints one line per variant: minutes, grams, colour changes, purge per change.  Never touches the input file."""
import json, re, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
BAMBU = r"C:\Program Files\Bambu Studio\bambu-studio.exe"
src, work = Path(sys.argv[1]), Path(sys.argv[2]); work.mkdir(parents=True, exist_ok=True)
def parse(v):
    try: return json.loads(v)
    except Exception: return v
def one(spec):
    name, _, kv = spec.partition(":"); d = work / name; d.mkdir(exist_ok=True)
    upd = dict(a.split("=", 1) for a in kv.split("|") if a) if kv else {}
    zi = zipfile.ZipFile(src)
    with zipfile.ZipFile(d / "in.3mf", "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            if it.filename.endswith((".gcode", ".md5")): continue
            b = zi.read(it.filename)
            if it.filename == "Metadata/project_settings.config" and upd:
                c = json.loads(b)
                for k, v in upd.items():
                    v = parse(v); c[k] = v if not isinstance(c.get(k), list) or isinstance(v, list) else [str(v)] * len(c[k])
                ds = c["different_settings_to_system"]; ds[0] = ";".join(sorted(set(filter(None, ds[0].split(";"))) | set(upd)))
                b = json.dumps(c, indent=4).encode()
            zo.writestr(it, b)
    r = subprocess.run([BAMBU, "--slice", "0", "--outputdir", str(d / "out"), str(d / "in.3mf")], capture_output=True, text=True, timeout=3600)
    try:
        res = json.load(open(d / "out" / "result.json")); pl = res["sliced_plates"][0]
    except Exception as e:
        return f"{name}: FAILED {e} {r.stdout[-300:]}"
    g = (d / "out" / "plate_1.gcode").read_text(errors="ignore")
    ch = len(re.findall(r"^M620 S\d+A", g, re.M)); purge = [float(x) for x in re.findall(r"^M620\.10 A1 \S+ L([\d.]+)", g, re.M)]
    return (f"{name:14s} {pl['total_predication'] / 60:7.0f} min  {sum(f['total_used_g'] for f in pl['filaments']):6.1f} g  changes {ch}  "
            f"purge/change {sum(purge) / max(len(purge), 1):5.0f} mm  warn {pl.get('warning_message')!r}  {kv}")
with ThreadPoolExecutor(int(__import__('os').environ.get("JOBS", "3"))) as ex:
    for line in ex.map(one, sys.argv[3:]): print(line, flush=True)
