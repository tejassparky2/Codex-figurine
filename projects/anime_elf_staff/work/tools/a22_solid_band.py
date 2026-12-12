"""Solid band in a READY 3MF (owner 2026-12-12: the neck snapped while removing supports; "make neck or any strong
should not snap while removing support on shipping").  Writes Metadata/layer_config_ranges.xml (Orca height-range
modifier, object id 1 = the form tilt_project uses and Snapmaker Orca honours) with 100 % infill + more walls for
each plate-Z band.  Usage: a22_solid_band.py in.3mf out.3mf ZMIN:ZMAX [ZMIN:ZMAX ...] [--walls 6] [--layer 0.16]"""
import sys, re, zipfile
a = [x for x in sys.argv[1:]]
walls = a[a.index("--walls") + 1] if "--walls" in a else "6"
layer = a[a.index("--layer") + 1] if "--layer" in a else "0.16"
src, dst = a[0], a[1]
bands = [tuple(map(float, x.split(":"))) for x in a[2:] if re.match(r"^[\d.]+:[\d.]+$", x)]
rng = "".join(f'  <range min_z="{z0:.4f}" max_z="{z1:.4f}">\n   <option opt_key="extruder">0</option>\n'
              f'   <option opt_key="layer_height">{layer}</option>\n   <option opt_key="sparse_infill_density">100%</option>\n'
              f'   <option opt_key="wall_loops">{walls}</option>\n  </range>\n' for z0, z1 in bands)
xml = f'<?xml version="1.0" encoding="utf-8"?>\n<objects>\n <object id="1">\n{rng} </object>\n</objects>\n'
zi = zipfile.ZipFile(src)
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        if it.filename == "Metadata/layer_config_ranges.xml": continue
        zo.writestr(it, zi.read(it.filename))
    zo.writestr("Metadata/layer_config_ranges.xml", xml)
print("solid bands", bands, "walls", walls, "->", dst)
