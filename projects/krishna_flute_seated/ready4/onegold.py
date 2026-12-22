"""Krishna: yellow -> gold (owner 2026-12-23 "go gold for all will use numaker molten golds"), black on head 4, green / white on head 3 so only two spools change after mom."""
import zipfile, re, json, sys, numpy as np
src, out = sys.argv[1:3]; z = zipfile.ZipFile(src); name = [i for i in z.namelist() if "Objects/" in i and i.endswith(".model")][0]; s = z.read(name).decode()
d = np.load(sys.argv[3]); V, F, col = d["V"], d["F"], d["col"]; zc = V[F][:, :, 2].mean(1) - V[:, 2].min()
new = col.copy(); yel = (col == "0C") & (zc < 52); blk = (col == "0C") & (zc >= 52); new[yel] = ""; new[blk] = "1C"; new[col == "1C"] = "0C"
print("yellow -> gold", yel.sum(), "z max", zc[yel].max().round(2), "| black", blk.sum(), "z min", zc[blk].min().round(2))
c, e = s.index("<triangles>"), s.index("</triangles>"); it = iter(new.tolist()); pc = re.compile(r' paint_color="[^"]*"')
def f(m):
    k = next(it); t = pc.sub("", m.group(0)); return t if not k else t[:-2].rstrip() + f' paint_color="{k}"/>'
body = re.sub(r"<triangle [^>]*/>", f, s[c:e]); rest = list(it); assert set(rest) <= {""}, "painted faces outside the main body"; nb = len(rest); print("main body", len(col) - nb, "| strength-box faces left alone", nb); t = s[:c] + body + s[e:]
S = json.loads(z.read("Metadata/project_settings.config")); C = ["#EFC304", "#E6BAA8", "#00B51B", "#0E0E10"]; print({k: v for k, v in S.items() if "colour" in k.lower() or k in ("support_filament", "support_interface_filament", "wipe_tower_filament", "wall_filament", "sparse_infill_filament")})
old = S["filament_colour"]
for k in ("filament_colour", "filament_multi_colour"):
    if S.get(k) == old or k == "filament_colour": S[k] = C
g = z.read("Metadata/custom_gcode_per_layer.xml").decode(); g = re.sub(r'<layer top_z="60\.48"[^>]*/>\n?', "", g); g = g.replace('extruder="4"', 'extruder="3"'); print(g)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as w:
    for i in z.infolist():
        x = z.read(i.filename)
        if i.filename == name: x = t.encode()
        elif i.filename.endswith("project_settings.config"): x = json.dumps(S, indent=4).encode()
        elif i.filename.endswith("custom_gcode_per_layer.xml"): x = g.encode()
        w.writestr(i.filename, x)
n = len(col) - nb; nv = s[:c].count("<vertex "); new, zc, F, yel, V = new[:n], zc[:n], F[:n], yel[:n], V[:nv]; assert F.max() < nv
lab = np.select([new == "", new == "8", (new == "0C") & (zc > 77.62) & (zc < 99.54), new == "0C"], [0, 1, 4, 2], 3).astype(np.int8)
old_l = np.where(yel, 5, lab).astype(np.int8); np.savez(sys.argv[4] + "/new.npz", v=V, f=F.astype(np.int32), l=lab); np.savez(sys.argv[4] + "/old.npz", v=V, f=F.astype(np.int32), l=old_l)
import os; print(out, os.path.getsize(out) / 2**20, "MiB")
