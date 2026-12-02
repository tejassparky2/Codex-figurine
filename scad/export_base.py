#!/usr/bin/env python3
"""Render figurine_base.scad into one STL per filament colour.

The plate, the letters and the ornaments are three different colours, so they
have to reach the slicer as three meshes. This drives the OpenSCAD CLI once per
part with the same parameter overrides, so the three files are guaranteed to
come from one consistent set of numbers -- the failure mode this exists to
prevent is exporting the letters, then nudging a size, then exporting the base,
and getting a plate whose pockets no longer line up with its own text.

Parameters given on the command line override the defaults inside the .scad;
anything not given keeps whatever the file says. Nothing here re-implements the
geometry -- it is a driver, like live_test.py.

  python scad/export_base.py --left AMITA --right YOGI --out projects/yogi/base

Then in Bambu Studio: open base.stl, right-click > Add part > Load, add
text.stl and ornaments.stl into the SAME object, and assign a filament to each
part. The three meshes share exact surfaces, so no alignment step is needed.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCAD_FILE = Path(__file__).resolve().parent / "figurine_base.scad"
PARTS = ("base", "text", "ornaments")

CANDIDATES = (
    r"C:\Program Files\OpenSCAD\openscad.exe",
    r"C:\Program Files\OpenSCAD (Nightly)\openscad.exe",
    r"C:\Program Files (x86)\OpenSCAD\openscad.exe",
    "/usr/bin/openscad",
    "/usr/local/bin/openscad",
    "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD",
)


def find_openscad(explicit=None):
    if explicit:
        if not Path(explicit).exists():
            sys.exit(f"openscad not found at {explicit}")
        return explicit
    on_path = shutil.which("openscad") or shutil.which("openscad.com")
    if on_path:
        return on_path
    for c in CANDIDATES:
        if Path(c).exists():
            return c
    sys.exit(
        "OpenSCAD not found. Install it (winget install OpenSCAD.OpenSCAD) or "
        "pass --openscad <path to openscad.exe>."
    )


def scad_literal(value):
    """Render a Python value as OpenSCAD source for -D."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


CAMERAS = {
    # gimbal: translate x,y,z, rotate x,y,z, distance. 0 distance plus
    # --viewall lets OpenSCAD frame the plate itself, whatever size it is.
    "three_quarter": ("--imgsize=1600,900", "--camera=0,0,0,65,0,25,0"),
    # straight at the front face -- the view to proofread a name on
    "front": ("--imgsize=1300,800", "--camera=0,0,0,90,0,0,0"),
}


def write_params(path, overrides):
    """Write a UTF-8 .scad that includes the model and overrides its defaults.

    Not -D on the command line: OpenSCAD reads argv through the machine's
    narrow codepage, so a Bengali name handed to -D arrives as "?????" and gets
    carved into the plate as five question marks -- silently, exit code 0. A
    file is read as UTF-8 and survives intact. It stays in the output folder as
    the record of exactly what was cut.

    OpenSCAD resolves each variable to its LAST assignment in a scope, so
    assignments after the include are what win.
    """
    lines = [
        "// Written by export_base.py -- the parameters this plate was cut with.",
        f"include <{SCAD_FILE.as_posix()}>",
        "",
    ]
    lines += [f"{k} = {scad_literal(v)};" for k, v in overrides.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(openscad, out_file, params_file, part, image=None, quiet=False):
    cmd = [openscad, "-o", str(out_file)]
    if image:
        size, camera = CAMERAS[image]
        cmd += [size, camera, "--autocenter", "--viewall",
                "--colorscheme=Tomorrow"]
    # part is ASCII, so this one is safe to pass as an argument.
    cmd += ["-D", f'part="{part}"', str(params_file)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    # OpenSCAD reports font substitutions and geometry warnings on stderr and
    # still exits 0; those are worth seeing, they are how you find out your
    # font had no glyph for a name.
    noise = (proc.stderr or "").strip()
    if noise:
        for line in noise.splitlines():
            if line.strip():
                print(f"  openscad: {line}", file=sys.stderr)
    if proc.returncode != 0:
        sys.exit(f"openscad failed ({proc.returncode}) writing {out_file}")
    if not Path(out_file).exists():
        sys.exit(f"openscad reported success but {out_file} was not written")
    if not quiet:
        print(f"  wrote {out_file}  "
              f"({Path(out_file).stat().st_size / 1024:.0f} kB)")


def centre_line(openscad, out, params, overrides):
    """Measure the line and return the text_h_offset that centres it.

    The layout anchors the names against the centre ornament, which is the only
    way to balance two names without font metrics -- but it means the line sits
    where the names' combined width puts it, not on the middle of the plate.
    OpenSCAD 2021 cannot measure a string, so this renders the letters once and
    measures the mesh instead. The letters' bounding box spans the whole line,
    centre ornament included, so its midpoint is the line's midpoint.
    """
    probe = out / "_centring_probe.stl"
    run(openscad, probe, params, "text", quiet=True)
    lo, hi = stl_bbox(probe)
    probe.unlink()
    if lo[0] == float("inf"):
        return overrides.get("text_h_offset", 0.0)
    return round(overrides.get("text_h_offset", 0.0) - (lo[0] + hi[0]) / 2, 3)


LITERAL = re.compile(r'^\s*([A-Za-z_]\w*)\s*=\s*(-?[\d.]+|"[^"]*"|true|false)\s*;')
DROPDOWN = re.compile(r'^\s*end_ornament\s*=.*//\s*\[([^\]]*)\]')


def ornament_choices():
    """The ornament names, read out of the .scad's own Customizer dropdown.

    Parsed rather than duplicated here, so adding a glyph to the table in the
    .scad is enough -- this stays in step with no second edit.
    """
    for line in SCAD_FILE.read_text(encoding="utf-8").splitlines():
        m = DROPDOWN.match(line)
        if m:
            return tuple(s.strip() for s in m.group(1).split(","))
    return None


def scad_defaults(path):
    """The parameter block's values, so the fit check knows the plate's size."""
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = LITERAL.match(line)
        if not m:
            continue
        name, raw = m.groups()
        if raw in ("true", "false"):
            value = raw == "true"
        elif raw.startswith('"'):
            value = raw[1:-1]
        else:
            value = float(raw)
        values.setdefault(name, value)  # first assignment wins: the top block
    return values


def stl_mesh(path):
    """Triangles out of an ASCII STL, unwelded.

    No vertex merging: each triangle keeps its own three vertices. The three
    parts are separate closed shells inside one object and must stay that way,
    and welding is what invents non-watertightness elsewhere in this pipeline.
    """
    verts = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line.startswith("vertex"):
            verts.append([float(v) for v in line.split()[1:4]])
    tris = [[i, i + 1, i + 2] for i in range(0, len(verts), 3)]
    return verts, tris


def write_3mf(out, colours, name):
    """One Bambu object, three shells, one filament slot per shell.

    The colour is per-triangle paint_color, not per-object: Bambu assigns
    filaments to painted regions, and this is the encoding the rest of this
    repo ships (never basematerials -- it shows no colour in Bambu Studio).

    The shells are the pocket-and-plug parts, the same ones the STLs use. The
    obvious alternative -- a solid plate with the letters simply overlapping
    into it -- was built and rendered, and it is worse: overlapping shells
    interpenetrate, render_3mf.py sorts the intersecting faces wrongly and the
    plate comes out striped white. Coincident faces cost a non_manifold warning
    in verify_3mf.py; interpenetrating ones cost a file nobody can eyeball.
    """
    sys.path.insert(0, str(SCAD_FILE.resolve().parent.parent / "scripts"))
    from mesh3mf import PAINT_CODES, write_bambu_project  # noqa: E402

    all_verts, all_tris, paint = [], [], []
    for slot, part in enumerate(PARTS):
        path = out / f"{part}.stl"
        if not path.exists():
            continue
        verts, tris = stl_mesh(path)
        if not tris:
            continue
        base = len(all_verts)
        all_verts += verts
        all_tris += [[a + base, b + base, c + base] for a, b, c in tris]
        paint += [PAINT_CODES[slot]] * len(tris)

    target = out / f"{name}.3mf"
    write_bambu_project(target, [(all_verts, all_tris, paint)],
                        filament_hex=list(colours), name=name)
    print(f"  wrote {target}  ({target.stat().st_size / 1024:.0f} kB)  "
          f"{len(all_tris)} triangles, {len(colours)} filaments")
    return target


def stl_bbox(path):
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line.startswith("vertex"):
            continue
        for i, part in enumerate(line.split()[1:4]):
            v = float(part)
            lo[i] = min(lo[i], v)
            hi[i] = max(hi[i], v)
    return lo, hi


def check_fit(out, cfg):
    """Confirm the artwork actually landed on the flat part of the face.

    The .scad asserts on nominal font size, which is an em box -- it cannot see
    that a Bengali matra reaches above it, or that a long name has run past the
    rounded corner. The exported mesh can. Anything that crosses onto the
    chamfer or the corner radius gets sliced by it and prints as a glyph with a
    bitten-off edge, which is the kind of defect you only notice after the
    print. Returns True if everything fits.
    """
    length, width = cfg["base_length"], cfg["base_width"]
    height, tc, bc = cfg["base_height"], cfg["top_chamfer"], cfg["bottom_chamfer"]
    r, taper = cfg["corner_radius"], cfg.get("taper", 0.0)
    if cfg["text_face"] == "front":
        # The plinth narrows with height, so the usable width is the width at
        # the line's own height, not at the base.
        z = height / 2 + cfg.get("text_v_offset", 0.0)
        half = length / 2 - taper * z / height - r
        limits = {0: (-half, half), 2: (bc, height - tc)}
        where = f"front face, x +-{half:.1f}, z {bc:.1f}..{height - tc:.1f}"
    else:
        half_x = length / 2 - taper - tc - r
        half_y = width / 2 - taper - tc - r
        limits = {0: (-half_x, half_x), 1: (-half_y, half_y)}
        where = f"top face, x +-{half_x:.1f}, y +-{half_y:.1f}"

    print(f"\nfit check ({where}):")
    ok = True
    boxes = {}
    for name in ("text", "ornaments"):
        path = out / f"{name}.stl"
        if not path.exists():
            continue
        lo, hi = stl_bbox(path)
        if lo[0] == float("inf"):
            print(f"  {name + '.stl':15s} empty")
            continue
        boxes[name] = (lo, hi)
        over = []
        for axis, (low, high) in limits.items():
            label = "xyz"[axis]
            if lo[axis] < low - 1e-6:
                over.append(f"{low - lo[axis]:.2f} mm past {label}min")
            if hi[axis] > high + 1e-6:
                over.append(f"{hi[axis] - high:.2f} mm past {label}max")
        span = "  ".join(f"{'xyz'[a]} {lo[a]:7.2f}..{hi[a]:6.2f}" for a in limits)
        print(f"  {name + '.stl':15s} {span}   "
              f"{'ok' if not over else 'OVER: ' + ', '.join(over)}")
        ok = ok and not over

    # Does the line still clear the ornaments at the ends? The end ornaments
    # sit at a fixed x, but the names grow outward from the centre, so a long
    # pair of names walks into them. Their inner edge is recoverable: the
    # ornament mesh's outermost x, mirrored about the known centre.
    if cfg["end_ornament"] != "none" and "text" in boxes and "ornaments" in boxes:
        ex = cfg["base_length"] / 2 - cfg["end_margin"]
        (tlo, thi), (olo, ohi) = boxes["text"], boxes["ornaments"]
        gaps = {"left": tlo[0] - (-ex + (-ex - olo[0])),
                "right": (ex - (ohi[0] - ex)) - thi[0]}
        worst = min(gaps.values())
        note = ("COLLIDES with the name" if worst < 0
                else "tight" if worst < 1.5 else "ok")
        print(f"  {'clearance':15s} left {gaps['left']:6.2f} mm   "
              f"right {gaps['right']:6.2f} mm   {note}")
        ok = ok and worst >= 0
    return ok


def main():
    ap = argparse.ArgumentParser(
        description="Export the name plinth as one STL per colour.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    ap.add_argument("--out", default="base_out", help="output directory")
    ap.add_argument("--left", help="left name")
    ap.add_argument("--right", help="right name (omit for a single-name plate)")
    ap.add_argument("--subtitle", help="small second line, e.g. a date")
    ap.add_argument("--names-file",
                    help="UTF-8 text file: line 1 = left name, line 2 = right "
                         "name, line 3 = subtitle. Safer than the shell for a "
                         "name you cannot type")
    ap.add_argument("--font", help='e.g. "Nirmala UI:style=Bold" for Bengali')
    ap.add_argument("--size", type=float, help="name font size, mm")
    ap.add_argument("--svg", help="SVG of the line, text converted to paths")
    ap.add_argument("--length", type=float, help="plate length, mm")
    ap.add_argument("--width", type=float, help="plate width, mm")
    ap.add_argument("--height", type=float, help="plate height, mm")
    ap.add_argument("--taper", type=float,
                    help="mm the top is pulled in per side (0 = straight slab)")
    ap.add_argument("--relief", type=float, help="letter relief height, mm")
    ap.add_argument("--grow", type=float,
                    help="mm added to every letter edge, to thicken strokes too "
                         "thin to print (try 0.15 for Indic scripts)")
    ap.add_argument("--engrave", action="store_true",
                    help="sink the letters in as an inlay instead of raising them")
    ap.add_argument("--face", choices=("front", "top"), help="face the line sits on")
    ap.add_argument("--shift", type=float,
                    help="slide names+centre ornament sideways, mm, to optically "
                         "centre an uneven pair of names")
    ap.add_argument("--one-string", action="store_true",
                    help="set the names and separator as one centred string -- "
                         "exact centring, but the separator prints in the "
                         "letters' colour")
    ap.add_argument("--separator",
                    help="separator for --one-string, spaces included "
                         '(default " heart ")')
    ap.add_argument("--no-center", "--no-centre", dest="center",
                    action="store_false",
                    help="skip the automatic centring pass and use text_h_offset "
                         "exactly as given")
    ap.add_argument("--center", "--centre", dest="center", action="store_true",
                    help=argparse.SUPPRESS)  # the default; kept so it can be typed
    ap.set_defaults(center=True)
    ornaments = ornament_choices()
    ap.add_argument("--end-ornament", choices=ornaments, metavar="NAME",
                    help="symbol at each end: " + ", ".join(ornaments or []))
    ap.add_argument("--centre-ornament", choices=ornaments, metavar="NAME",
                    help="symbol between the names, same list")
    ap.add_argument("--3mf", dest="threemf", action="store_true",
                    help="also write a coloured Bambu 3MF: one object, the "
                         "plate/letters/ornaments already on filaments 1/2/3, "
                         "then verify and render it")
    ap.add_argument("--colors", "--colours", dest="colours",
                    default="1A1A1A,F5F5F5,D62828",
                    help="filament hex for plate,letters,ornaments")
    ap.add_argument("--single", action="store_true",
                    help="also write base_single.stl: everything fused, one colour")
    ap.add_argument("--png", action="store_true",
                    help="also render preview.png (3/4 view) and front.png "
                         "(head-on, the view to proofread the name on)")
    ap.add_argument("--allow-overhang", action="store_true",
                    help="export even if the artwork runs onto the chamfer")
    ap.add_argument("--openscad", help="path to openscad.exe")
    args = ap.parse_args()

    openscad = find_openscad(args.openscad)

    if args.names_file:
        lines = Path(args.names_file).read_text(encoding="utf-8").splitlines()
        lines += [""] * (3 - len(lines))
        args.left, args.right, args.subtitle = (s.strip() for s in lines[:3])

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    overrides = {}
    for flag, name in (
        ("left", "name_left"), ("right", "name_right"), ("subtitle", "subtitle"),
        ("font", "name_font"), ("size", "name_size"), ("svg", "svg_file"),
        ("length", "base_length"), ("width", "base_width"),
        ("height", "base_height"), ("taper", "taper"),
        ("relief", "relief_height"),
        ("grow", "stroke_grow"), ("separator", "separator"),
        ("face", "text_face"), ("shift", "text_h_offset"),
        ("end_ornament", "end_ornament"),
        ("centre_ornament", "centre_ornament"),
    ):
        value = getattr(args, flag.replace("-", "_"))
        if value is not None:
            overrides[name] = value
    if args.engrave:
        overrides["emboss"] = False
    if args.one_string:
        overrides["line_mode"] = "one_string"
    if args.svg:
        overrides["svg_file"] = str(Path(args.svg).resolve())

    params = out / "plate_params.scad"
    write_params(params, overrides)
    print(f"openscad: {openscad}\nparams:   {params}")

    # Centring is on by default: every route into this file that does not
    # measure the mesh can only get the line approximately centred, and an
    # off-centre nameplate is the first thing anyone notices.
    if args.center:
        overrides["text_h_offset"] = centre_line(openscad, out, params,
                                                 overrides)
        write_params(params, overrides)
        print(f"centred:  text_h_offset = {overrides['text_h_offset']} mm")

    for part in PARTS:
        run(openscad, out / f"{part}.stl", params, part)
    if args.single:
        run(openscad, out / "base_single.stl", params, "all")
    if args.png:
        run(openscad, out / "preview.png", params, "preview",
            image="three_quarter")
        run(openscad, out / "front.png", params, "preview", image="front")

    cfg = {**scad_defaults(SCAD_FILE), **overrides}
    fits = check_fit(out, cfg) or args.allow_overhang

    if args.threemf and fits:
        colours = [c.strip() for c in args.colours.split(",") if c.strip()]
        target = write_3mf(out, colours, out.name or "plate")
        # Stage 5's rule, and it applies to anything with colour in it: a file
        # that passes every programmatic check can still open blank or wrongly
        # coloured, so both tools run on every file, every time.
        scripts = SCAD_FILE.resolve().parent.parent / "scripts"
        for tool, extra in ((scripts / "verify_3mf.py", []),
                            (scripts / "render_3mf.py",
                             ["-o", str(out / "3mf_views.png")])):
            print(f"\n--- {tool.name} ---")
            proc = subprocess.run([sys.executable, str(tool), str(target)] + extra,
                                  capture_output=True, text=True)
            print((proc.stdout or "").strip() or (proc.stderr or "").strip())
            if proc.returncode != 0:
                sys.exit(f"{tool.name} rejected {target}")

    print(f"\n{len(PARTS)} parts in {out.resolve()}")
    if not fits:
        sys.exit(
            "REFUSING to sign this off: the artwork runs onto the chamfer or "
            "the corner radius, or a name has walked into an end ornament.\n"
            "Raise base_height / base_length, cut name_size, move the line with "
            "--shift, or raise end_margin. The files above are written -- look "
            "at front.png.\nPass --allow-overhang if you have looked and you "
            "want it anyway."
        )
    print("Load base.stl in Bambu Studio, then right-click > Add part > Load "
          "for text.stl and ornaments.stl, and give each part its filament.")


if __name__ == "__main__":
    main()
