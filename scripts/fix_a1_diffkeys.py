"""Bambu/Orca project: list every process key that differs from the inherited system preset in
different_settings_to_system[0] (a copied user preset keeps layer_height 0.2 under a '0.16mm' preset name; without the
key the GUI slices at 0.16).  usage: fix_a1_diffkeys.py file.3mf [key ...]  (default: layer_height)"""
import json, sys, zipfile, os
src = sys.argv[1]; keys = sys.argv[2:] or ["layer_height"]
zi = zipfile.ZipFile(src); tmp = src + ".tmp"
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        b = zi.read(it.filename)
        if it.filename == "Metadata/project_settings.config":
            c = json.loads(b); d = c["different_settings_to_system"]
            s = set(filter(None, d[0].split(";"))) | set(keys); d[0] = ";".join(sorted(s)); b = json.dumps(c, indent=4).encode()
            print(os.path.basename(src), "process diff keys +", keys, "layer_height", c.get("layer_height"))
        zo.writestr(it, b)
zi.close(); os.replace(tmp, src)
