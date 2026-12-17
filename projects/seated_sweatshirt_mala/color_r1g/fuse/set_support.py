"""Set easy-removal support settings in a READY 3MF (owner 2026-12-11: "give with this support settings upfront").
usage: python set_support.py in.3mf out.3mf"""
import json, sys, zipfile
from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
try:
    import fastzip; fastzip.install()     # big mesh written on all cores
except ImportError:
    pass
src, dst = sys.argv[1:3]
SET = {"support_top_z_distance": "0.2", "support_bottom_z_distance": "0.2", "support_object_xy_distance": "0.5",
       "support_interface_top_layers": "2", "support_interface_spacing": "0.3", "support_type": "tree(auto)",
       "support_style": "organic", "support_wall_loops": "0", "enable_support": "1", **({"support_on_build_plate_only": "1"} if "--plate-only" in sys.argv else {})}
zi = zipfile.ZipFile(src)
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        b = zi.read(it.filename)
        if it.filename == "Metadata/project_settings.config":
            c = json.loads(b)
            c.update(SET)
            d = c["different_settings_to_system"]
            keys = set(filter(None, d[0].split(";"))) | set(SET)
            d[0] = ";".join(sorted(keys))
            b = json.dumps(c, indent=4).encode()
        zo.writestr(it, b)
print("set", SET, "->", dst)
