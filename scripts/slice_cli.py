#!/usr/bin/env python3
"""Slice a painted 3MF headlessly with OrcaSlicer / Snapmaker Orca, for checking.

    python scripts/slice_cli.py model.3mf -o out_dir
    python scripts/slice_cli.py model.3mf -o out_dir --slicer snapmaker --tilt-x -34.5

Why (2026-11-30): every delivery so far said "NOT sliced", because nobody had a
working command line.  Escapes that only a slicer shows (blank plate, colorgroup
imported with no colour, reversed faces, non-manifold micro edges, a colour on
the wrong head) reached the owner.  This script produces real G-code so that
`verify_gcode.py` can check it.  It is a CHECK, not the owner's print file: the
owner still slices his own project in the GUI with his own settings.

What it does:
  1. Resolves the slicer's own U1 system presets (machine, process, filament),
     following every `inherits` / `include`, into flat JSON files.  The CLI
     refuses presets that still inherit from system presets it has not loaded.
  2. Optionally writes a tilted copy of the model (rotation about X, degrees;
     the owner's default is -34.5, face up).  Paint is per triangle, so a pure
     rotation keeps every code verbatim.
  3. Runs `<slicer> --slice 0 --load-settings ... --load-filaments ...
     --export-3mf ... --outputdir ...`, with a timeout, and records the exit
     code, the time and the log tail in `slice_report.json`.
  4. Pulls the G-code out (a loose .gcode file or Metadata/plate_N.gcode in the
     exported 3MF).

Exit code 0 means G-code was produced.  Anything else is reported, never hidden.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

SLICERS = {
    "orca": Path(r"C:\Program Files\OrcaSlicer\orca-slicer.exe"),
    "snapmaker": Path(r"C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe"),
}
VENDOR = "Snapmaker"
DEFAULT_MACHINE = "Snapmaker U1 (0.4 nozzle)"
# preset names differ between upstream Orca and the Snapmaker fork
DEFAULTS = {
    "orca": ("0.20 Standard @Snapmaker U1 (0.4 nozzle)", "Snapmaker PLA @U1"),
    "snapmaker": ("0.20mm Standard @Snapmaker U1 (0.4 nozzle)",
                  "Snapmaker PLA Basic @U1"),
}


# ---------------------------------------------------------------- presets ---
def _index_profiles(root: Path) -> dict[tuple[str, str], Path]:
    """(kind, name) -> json path, for every preset under resources/profiles."""
    idx: dict[tuple[str, str], Path] = {}
    for kind in ("machine", "process", "filament"):
        for p in root.glob(f"*/{kind}/**/*.json"):
            try:
                name = json.loads(p.read_text(encoding="utf-8-sig")).get("name") or p.stem
            except Exception:
                continue
            # vendor-local presets win over same-named ones elsewhere
            if (kind, name) not in idx or VENDOR in p.parts:
                idx[(kind, name)] = p
    return idx


def resolve_preset(idx, kind: str, name: str, _seen=None) -> dict:
    """Flatten one preset: parents first, then includes, then own keys."""
    _seen = _seen or set()
    if (kind, name) in _seen:
        raise SystemExit(f"preset inheritance loop at {kind}/{name}")
    _seen.add((kind, name))
    path = idx.get((kind, name))
    if path is None:
        raise SystemExit(f"preset not found: {kind}/{name}")
    own = json.loads(path.read_text(encoding="utf-8-sig"))
    out: dict = {}
    parent = own.get("inherits")
    if parent:
        out.update(resolve_preset(idx, kind, parent, _seen))
    for inc in own.get("include", []) or []:
        out.update(resolve_preset(idx, kind, inc, _seen))
    out.update({k: v for k, v in own.items() if k not in ("inherits", "include")})
    return out


def write_flat_presets(slicer_exe: Path, out: Path, machine: str, process: str,
                       filament: str, n_filaments: int) -> tuple[Path, Path, Path]:
    root = slicer_exe.parent / "resources" / "profiles"
    idx = _index_profiles(root)
    pdir = out / "profiles"
    pdir.mkdir(parents=True, exist_ok=True)
    files = []
    for kind, name in (("machine", machine), ("process", process),
                       ("filament", filament)):
        # Recipe measured 2026-11-30 on OrcaSlicer 2.4.2 (see EXP-094):
        #  * every key FLATTENED -- an inherit-only user preset loads with empty
        #    G-code and fails "Relative extruder addressing requires G92 E0";
        #  * but `inherits` kept = the system name: the CLI's compatibility test
        #    compares the process's own `compatible_printers` with the printer's
        #    *system* name (its inherits), and exits -17 otherwise;
        #  * a user name different from the system name.
        cfg = resolve_preset(idx, kind, name)
        cfg["inherits"] = name
        cfg["name"] = name + " - cli"
        cfg["from"] = "User"
        cfg["type"] = kind
        cfg.pop("instantiation", None)
        cfg.pop("setting_id", None)
        if kind in ("process", "filament"):
            cfg["compatible_printers"] = [machine]
            cfg["compatible_printers_condition"] = ""
        f = pdir / f"{kind}.json"
        f.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        files.append(f)
    return files[0], files[1], files[2]


# ------------------------------------------------------------------- tilt ---
_V = re.compile(rb'<vertex\s+x="([^"]+)"\s+y="([^"]+)"\s+z="([^"]+)"\s*/>')


def write_tilted_copy(src: Path, dst: Path, deg: float) -> None:
    """Rotate every <vertex> about X by `deg` and drop the model back onto z=0.

    Text-level rewrite: triangles and their paint attributes are untouched.
    """
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    with zipfile.ZipFile(src) as zin:
        names = zin.namelist()
        models = [n for n in names if n.endswith(".model")]
        # pass 1: z range after rotation, over every mesh file
        zmin = math.inf
        for n in models:
            for m in _V.finditer(zin.read(n)):
                y, z = float(m.group(2)), float(m.group(3))
                zmin = min(zmin, y * s + z * c)
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
            for n in names:
                data = zin.read(n)
                if n in models:
                    def rot(m):
                        x, y, z = (float(g) for g in m.groups())
                        y2, z2 = y * c - z * s, y * s + z * c - zmin
                        return b'<vertex x="%s" y="%.6f" z="%.6f"/>' % (
                            m.group(1), y2, z2)
                    data = _V.sub(rot, data)
                zout.writestr(n, data)


# ------------------------------------------------------------------- main ---
def project_filament_count(path: Path) -> int:
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.endswith("project_settings.config"):
                try:
                    return len(json.loads(z.read(n)).get("filament_colour", [])) or 1
                except Exception:
                    pass
    return 1


def extract_gcode(out: Path, exported_3mf: Path) -> list[Path]:
    found = sorted(out.glob("*.gcode"))
    if exported_3mf.exists():
        with zipfile.ZipFile(exported_3mf) as z:
            for n in z.namelist():
                if re.fullmatch(r"Metadata/plate_\d+\.gcode", n):
                    dest = out / Path(n).name
                    dest.write_bytes(z.read(n))
                    found.append(dest)
    return sorted(set(found))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", type=Path, help="painted paint_color 3MF")
    ap.add_argument("-o", "--outdir", type=Path, required=True)
    ap.add_argument("--slicer", choices=sorted(SLICERS), default="orca")
    ap.add_argument("--slicer-exe", type=Path, help="override the slicer path")
    ap.add_argument("--machine", default=DEFAULT_MACHINE)
    ap.add_argument("--process", help="process preset (default per slicer)")
    ap.add_argument("--filament", help="filament preset (default per slicer)")
    ap.add_argument("--filaments", type=int, default=0,
                    help="filament count (default: from the 3MF's project settings)")
    ap.add_argument("--tilt-x", type=float, default=None,
                    help="rotate about X by this many degrees first (owner: -34.5)")
    ap.add_argument("--timeout", type=int, default=3600, help="seconds")
    ap.add_argument("--extra", nargs=argparse.REMAINDER, default=[],
                    help="extra raw CLI arguments, passed through last")
    a = ap.parse_args(argv)
    a.process = a.process or DEFAULTS[a.slicer][0]
    a.filament = a.filament or DEFAULTS[a.slicer][1]

    exe = a.slicer_exe or SLICERS[a.slicer]
    if not exe.exists():
        raise SystemExit(f"slicer not found: {exe}")
    out = a.outdir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    model = a.model.resolve()
    if a.tilt_x is not None:
        tilted = out / f"{model.stem}_tilt{a.tilt_x:+.1f}.3mf"
        print(f"  tilting {a.tilt_x:+.1f} deg about X -> {tilted.name}")
        write_tilted_copy(model, tilted, a.tilt_x)
        model = tilted

    n_fil = a.filaments or project_filament_count(model)
    mach, proc, fil = write_flat_presets(exe, out, a.machine, a.process,
                                         a.filament, n_fil)
    exported = out / "sliced.3mf"
    cmd = [str(exe), "--slice", "0", "--outputdir", str(out),
           "--export-3mf", exported.name,   # bare name: the CLI joins it to --outputdir
           "--load-settings", f"{mach};{proc}",
           "--load-filaments", ";".join([str(fil)] * n_fil),
           *a.extra, str(model)]
    print("  " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=a.timeout,
                           errors="replace")
        rc, so, se = r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        rc, so, se = "timeout", e.stdout or "", e.stderr or ""
    dt = time.time() - t0
    gcodes = extract_gcode(out, exported)
    report = {
        "model": str(a.model), "sliced_model": str(model), "slicer": str(exe),
        "machine": a.machine, "process": a.process, "filament": a.filament,
        "filaments": n_fil, "tilt_x": a.tilt_x, "exit_code": rc,
        "seconds": round(dt, 1), "gcode": [str(g) for g in gcodes],
        "stdout_tail": (so or "")[-3000:], "stderr_tail": (se or "")[-3000:],
    }
    (out / "slice_report.json").write_text(json.dumps(report, indent=2),
                                           encoding="utf-8")
    print(f"  exit {rc} after {dt:.1f} s; G-code: "
          f"{', '.join(g.name for g in gcodes) or 'NONE'}")
    if not gcodes:
        print("  stderr tail:\n" + (se or "")[-1500:])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
