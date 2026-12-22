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
# preset names differ between upstream Orca and the Snapmaker fork; 0.16 mm = what every READY file prints at
# (RULES 5.13, owner 2026-12-05; was 0.20 until then)
DEFAULTS = {
    "orca": ("0.16 Optimal @Snapmaker U1 (0.4 nozzle)", "Snapmaker PLA @U1"),
    "snapmaker": ("0.16mm Standard @Snapmaker U1 (0.4 nozzle)",
                  "Generic PLA @U1 0.4 nozzle"),          # what every READY file uses
}


# ---------------------------------------------------------------- presets ---
def _index_profiles(root: Path) -> dict[tuple[str, str], list[Path]]:
    """(kind, name) -> every json path with that preset name, under resources/profiles.

    Several vendors ship presets with the SAME name (each vendor folder has its
    own `fdm_machine_common`, `fdm_process_common`, ...).  Keeping only the first
    one found (Anker, alphabetically) gave Bambu presets Anker's parents: the A1
    project came out with absolute E and the wrong machine defaults (2026-12-02).
    So every candidate is kept and `resolve_preset` picks by vendor folder."""
    idx: dict[tuple[str, str], list[Path]] = {}
    for kind in ("machine", "process", "filament"):
        for p in root.glob(f"*/{kind}/**/*.json"):
            try:
                name = json.loads(p.read_text(encoding="utf-8-sig")).get("name") or p.stem
            except Exception:
                continue
            idx.setdefault((kind, name), []).append(p)
    return idx


def _pick(paths: list[Path], root: Path, vendor: str | None) -> Path:
    """Same vendor folder as the child preset first, then Snapmaker, then any."""
    def vend(p):
        return p.relative_to(root).parts[0]
    for want in (vendor, VENDOR):
        for p in paths:
            if want and vend(p) == want:
                return p
    return paths[0]


def resolve_preset(idx, kind: str, name: str, _seen=None, root: Path | None = None,
                   vendor: str | None = None) -> dict:
    """Flatten one preset: parents first, then includes, then own keys.
    Parents and includes come from the child's own vendor folder."""
    _seen = _seen or set()
    if (kind, name) in _seen:
        raise SystemExit(f"preset inheritance loop at {kind}/{name}")
    _seen.add((kind, name))
    paths = idx.get((kind, name))
    if not paths:
        raise SystemExit(f"preset not found: {kind}/{name}")
    if root is None:
        raise SystemExit("resolve_preset needs the profiles root")
    path = _pick(paths, root, vendor)
    vendor = path.relative_to(root).parts[0]
    own = json.loads(path.read_text(encoding="utf-8-sig"))
    out: dict = {}
    parent = own.get("inherits")
    if parent:
        out.update(resolve_preset(idx, kind, parent, _seen, root, vendor))
    for inc in own.get("include", []) or []:
        out.update(resolve_preset(idx, kind, inc, _seen, root, vendor))
    out.update({k: v for k, v in own.items() if k not in ("inherits", "include")})
    return out


def apply_overrides(cfg: dict, kind: str, sets: list[str]) -> None:
    """--set kind.key=value: change one key of a flattened preset.  A key that
    holds a list in the preset (per-extruder / per-filament values) gets the
    value as a one-element list, so the CLI parses it the same way."""
    for s in sets:
        k, _, v = s.partition("=")
        knd, _, key = k.partition(".")
        if knd != kind:
            continue
        cfg[key] = [v] if isinstance(cfg.get(key), list) else v


def write_flat_presets(slicer_exe: Path, out: Path, machine: str, process: str,
                       filament: str, n_filaments: int, sets: list[str] = (),
                       label: str = "cli") -> tuple[Path, Path, Path]:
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
        cfg = resolve_preset(idx, kind, name, root=root)
        cfg["inherits"] = name
        cfg["name"] = name + " - " + label
        apply_overrides(cfg, kind, list(sets))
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


def write_placed_copy(src: Path, gcode: Path, dst: Path) -> None:
    """sliced.3mf without the slicer's own export (Snapmaker Orca 2.4.2 crashes on --export-3mf, 2026-12-22): the model
    moved to where the G-code prints it.  Outer walls against the mesh: same size within 1.5 mm or it stops (turned part)."""
    lo, hi, wall, x, y = [math.inf] * 2, [-math.inf] * 2, False, 0.0, 0.0
    num = re.compile(r"([XYE])(-?[0-9.]+)")
    with open(gcode, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            if ln.startswith(";TYPE:"):
                wall = ln[6:].strip() in ("Outer wall", "Overhang wall")
            elif ln.startswith(("G1 ", "G0 ")):
                m = {k: float(v) for k, v in num.findall(ln.split(";")[0])}
                nx, ny = m.get("X", x), m.get("Y", y)
                if wall and m.get("E", 0) > 0:
                    lo = [min(lo[0], x, nx), min(lo[1], y, ny)]; hi = [max(hi[0], x, nx), max(hi[1], y, ny)]
                x, y = nx, ny
    with zipfile.ZipFile(src) as zin:
        models = [n for n in zin.namelist() if n.endswith(".model")]
        P = [(float(m.group(1)), float(m.group(2)), float(m.group(3))) for n in models for m in _V.finditer(zin.read(n))]
        a = [min(p[k] for p in P) for k in (0, 1)]; b = [max(p[k] for p in P) for k in (0, 1)]
        off = [abs((hi[k] - lo[k]) - (b[k] - a[k])) for k in (0, 1)]
        if max(off) > 1.5:
            raise SystemExit(f"the G-code outline is {off} mm off the model: the slicer turned or cut it, no placement")
        d = [(lo[k] + hi[k] - a[k] - b[k]) / 2 for k in (0, 1)]
        place = rf'\g<1> transform="1 0 0 0 1 0 0 0 1 {d[0]:.6f} {d[1]:.6f} {-min(p[2] for p in P):.6f}"'.encode()   # as the slicer writes it
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
            for n in zin.namelist():
                data = zin.read(n)
                if n in models:
                    data = re.sub(rb'(<item [^>]*?) transform="[^"]*"', rb"\1", data)
                    data = re.sub(rb'(<item objectid="\d+")', place, data)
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
    ap.add_argument("--slicer", choices=sorted(SLICERS), default="snapmaker",
                    help="snapmaker = the program the owner prints with (default since 2026-12-22: upstream OrcaSlicer 2.5.3 packs its presets into .opc archives)")
    ap.add_argument("--slicer-exe", type=Path, help="override the slicer path")
    ap.add_argument("--machine", default=DEFAULT_MACHINE)
    ap.add_argument("--process", help="process preset (default per slicer)")
    ap.add_argument("--filament", help="filament preset (default per slicer)")
    ap.add_argument("--filaments", type=int, default=0,
                    help="filament count (default: from the 3MF's project settings)")
    ap.add_argument("--tilt-x", type=float, default=None,
                    help="rotate about X by this many degrees first (owner: -34.5)")
    ap.add_argument("--set", action="append", default=[], metavar="KIND.KEY=VALUE",
                    help="override one preset key, e.g. process.sparse_infill_density=100%% "
                         "or filament.filament_colour=#000000 (repeatable).  The exported "
                         "3MF then carries these settings for the owner to open and print")
    ap.add_argument("--label", default="cli",
                    help="suffix for the preset names the exported project shows")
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
                                         a.filament, n_fil, a.set, a.label)
    exported = out / "sliced.3mf"
    for old in [*out.glob("*.gcode"), exported]:
        old.unlink(missing_ok=True)                  # a slice left from an earlier run must never be judged as this one
    cmd = [str(exe), "--slice", "0", "--outputdir", str(out),
           *(["--export-3mf", exported.name] if a.slicer == "orca" else []),   # bare name: the CLI joins it to --outputdir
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
    if gcodes and rc == 0 and not exported.exists():
        write_placed_copy(model, gcodes[0], exported)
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
    if gcodes and rc != 0:
        print(f"  the slicer ended with code {rc}: its G-code may be cut short, not used")
        return 1
    if not gcodes:
        print("  stderr tail:\n" + (se or "")[-1500:])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
