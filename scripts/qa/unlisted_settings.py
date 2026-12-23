"""unlisted_settings.py FILE.3mf ...   |   unlisted_settings.py --fix IN.3mf OUT.3mf : settings our file changes but does not LIST as changed (different_settings_to_system).  The owner's Orca / Bambu then quietly puts the preset value back and slices
something else than we checked (2026-12-23: first layer 0.16 in our dog file, 0.20 in his Orca -> two support branches grew into the dog's mouth that our slice never had; before that: layer_height, 2026-12-05).
Reads the real system preset with everything it inherits.  Exit 1 if a setting that changes the print is not listed."""
import json, sys, zipfile
from pathlib import Path
ROOTS = [Path(r"C:/Program Files/Snapmaker_Orca/resources/profiles"), Path(r"C:/Program Files/Bambu Studio/resources/profiles")]
SKIP = {"name", "from", "type", "inherits", "instantiation", "setting_id", "version", "compatible_printers", "compatible_printers_condition", "print_settings_id", "filename_format", "print_extruder_id", "print_extruder_variant", "smooth_coefficient"}
MATTERS = ("layer", "support", "raft", "wall", "infill", "seam", "speed", "accel", "width", "flow", "brim", "tower", "prime", "gap", "bridge", "overhang", "iron", "skirt", "shell", "surface", "resolution", "compensation", "arachne", "generator", "thin", "sequence")


def preset(name, root):
    """a process preset with everything it inherits, or None"""
    idx = {}
    for f in root.glob("*/process/*.json"): idx.setdefault(f.stem, f)
    out, chain = {}, []
    while name:
        f = idx.get(name)
        if f is None: return None if not chain else merge(chain)
        d = json.loads(f.read_text(encoding="utf-8")); chain.append(d); name = d.get("inherits")
    return merge(chain)


def merge(chain):
    o = {}
    for d in reversed(chain): o.update(d)
    return o


def same(a, b):
    f = lambda v: [str(x) for x in v] if isinstance(v, list) else [str(v)]
    a, b = f(a), f(b)
    if len(a) != len(b): a, b = a[:1], b[:1]
    def n(x):
        try: return float(x.rstrip("%"))
        except ValueError: return x
    return [n(x) for x in a] == [n(x) for x in b]


def align(c):
    """put every unlisted difference back to the preset value (= what his slicer does when it opens the file); returns the rows changed.  c = the project settings as a dict"""
    rows = unlisted(c)[1] or []
    for k, a, b in rows: c[k] = [str(a)] * len(b) if isinstance(b, list) and not isinstance(a, list) else a
    return rows


def unlisted(path):
    c = path if isinstance(path, dict) else json.loads(zipfile.ZipFile(path).read("Metadata/project_settings.config")); name = c.get("print_settings_id", ""); listed = set(filter(None, (c.get("different_settings_to_system") or [""])[0].split(";")))
    for r in ROOTS:
        s = preset(name, r) if r.exists() else None
        if s: break
    else: return name, None, listed
    return name, [(k, s[k], c[k]) for k in sorted(s) if k in c and k not in SKIP and k not in listed and any(m in k for m in MATTERS) and not same(s[k], c[k])], listed


if __name__ == "__main__":
    if sys.argv[1] == "--fix":
        a = zipfile.ZipFile(sys.argv[2]); w = zipfile.ZipFile(sys.argv[3], "w", zipfile.ZIP_DEFLATED, compresslevel=6)
        for i in a.infolist():
            x = a.read(i.filename)
            if i.filename == "Metadata/project_settings.config": c = json.loads(x); print("as his slicer has it:", [(k, b, "->", v) for k, v, b in align(c)]); x = json.dumps(c, indent=4).encode()
            w.writestr(i, x)
        w.close(); sys.exit(0)
    bad = 0
    for p in sys.argv[1:]:
        name, rows, listed = unlisted(p)
        if rows is None: print(Path(p).name, "| preset not found:", repr(name)); continue
        print(Path(p).name, "| preset", name, "| listed", len(listed), "| NOT listed", len(rows))
        for k, a, b in rows: print(f"   FAIL {k}: preset {a}, our file {b} -> his slicer uses {a}")
        bad += len(rows)
    sys.exit(1 if bad else 0)
