"""blender_render_3mf.py -- product-photo render of a paint_color 3MF in its filament colours (Blender Cycles).

    blender --background --factory-startup --python blender_render_3mf.py -- part.3mf out.png [--elev 55] [--yaw -20]
        [--size 1600x1100] [--samples 128]

Reads exactly what the slicer reads: the mesh, the per-triangle paint_color codes and the project's filament_colour
list. One mesh per filament, satin plastic material, a plain light studio sweep (no props), soft key + fill light,
camera framed on the bounding box. 1 unit = 1 mm. Use it for the customer preview; top_view.py is the quick check."""
import argparse
import json
import math
import re
import sys
import zipfile

import bpy
import numpy as np
from mathutils import Vector

ap = argparse.ArgumentParser(prog="blender_render_3mf.py")
ap.add_argument("model"); ap.add_argument("out")
ap.add_argument("--elev", type=float, default=55.0, help="camera elevation, degrees above the bed")
ap.add_argument("--yaw", type=float, default=-20.0, help="camera turn about Z, degrees (0 = from the front, -y)")
ap.add_argument("--size", default="1600x1100"); ap.add_argument("--samples", type=int, default=128)
g = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

PAINT = ["4", "8", "0C", "1C", "2C", "3C", "4C", "5C", "6C", "7C", "8C", "9C", "AC", "BC", "CC", "DC"]
z = zipfile.ZipFile(g.model)
V, F, S, off = [], [], [], 0
for n in [n for n in z.namelist() if n.endswith(".model")]:
    s = z.read(n).decode("utf-8", "replace")
    v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s), float)
    if not len(v):
        continue
    tri = re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"([^/]*)/>', s)
    F.append(np.array([t[:3] for t in tri], int) + off); V.append(v); off += len(v)
    for t in tri:
        m = re.search(r'paint_color="([^"]+)"', t[3])
        S.append(PAINT.index(m.group(1)) if m and m.group(1) in PAINT else 0)
V = np.concatenate(V); F = np.concatenate(F); S = np.array(S)
cols = json.loads(z.read("Metadata/project_settings.config")).get("filament_colour", ["#808080"]) \
    if "Metadata/project_settings.config" in z.namelist() else ["#808080"]
V = V - [(V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2, V[:, 2].min()]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def srgb(h):
    return [((int(h.lstrip("#")[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)]


def material(name, rgb, rough=0.38):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.05
    return m


for k in np.unique(S):
    f = F[S == k]
    used = np.unique(f); remap = np.full(len(V), -1); remap[used] = np.arange(len(used))
    me = bpy.data.meshes.new(f"slot{k + 1}")
    me.from_pydata(V[used].tolist(), [], remap[f].tolist()); me.update()
    me.materials.append(material(f"slot{k + 1}", srgb(cols[min(k, len(cols) - 1)])))
    ob = bpy.data.objects.new(f"slot{k + 1}", me); sc.collection.objects.link(ob)

ext = V.max(0) - V.min(0); R = float(np.linalg.norm(ext)) / 2; zc = ext[2] / 2
bpy.ops.mesh.primitive_plane_add(size=R * 60, location=(0, 0, -0.01))
fl = bpy.context.object; fl.data.materials.append(material("sweep", (0.62, 0.62, 0.64), 0.6))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.9, 0.92, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.15
for nm, pos, e, size in (("key", (-1.6, -2.2, 3.0), 1.0, 3.0), ("fill", (2.4, -1.0, 1.6), 0.35, 4.0),
                         ("rim", (0.5, 2.5, 2.0), 0.4, 2.0)):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy = 60 * e * R * R; ld.size = size * R
    lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo); lo.location = Vector(pos) * R
    lo.rotation_euler = (Vector((0, 0, zc)) - lo.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("cam"); cd.lens = 90; cd.clip_start = 0.1; cd.clip_end = R * 400
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
el, yw = math.radians(g.elev), math.radians(g.yaw)
W, H = map(int, g.size.split("x"))
dist = R / math.tan(math.atan(36 / 2 / cd.lens) * min(1, H / W)) * 0.75
cam.location = (dist * math.cos(el) * math.sin(yw), -dist * math.cos(el) * math.cos(yw), zc + dist * math.sin(el))
cam.rotation_euler = (Vector((0, 0, zc)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "CYCLES"; sc.cycles.samples = g.samples; sc.cycles.use_denoising = True
try:
    pref = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            pref.compute_device_type = kind; pref.get_devices()
            if any(d.type == kind for d in pref.devices):
                for d in pref.devices:
                    d.use = True
                sc.cycles.device = "GPU"; break
        except TypeError:
            continue
except Exception as e:
    print("GPU setup failed:", e)
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.filepath = g.out
bpy.ops.render.render(write_still=True)
print("render ->", g.out, f"{len(F)} faces, {len(np.unique(S))} filaments {cols}")
