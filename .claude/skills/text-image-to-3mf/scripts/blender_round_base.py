"""blender_round_base.py -- round display base built in Blender: cobblestone top with a brick rim, a name in STANDING 3D
letters across the front, and a quote wrapped round the side wall. Three colours (body, name, quote), one STL per
colour, cut with the pocket + plug rule so the parts share faces and never overlap.

    blender --background --factory-startup --python blender_round_base.py -- \
        --name "HAPPY BIRTHDAY" --side "TEXT ROUND THE SIDE" --diameter 90 --out OUTDIR [--render]
    python parts_to_3mf.py OUTDIR/body.stl:#8C979D OUTDIR/name.stl:#BB1E10 OUTDIR/side.stl:#F1ECE1 -o base.3mf

1 Blender unit = 1 mm. Needs Blender 4.5+ for the Manifold boolean solver (falls back to Exact). The figure is glued
on top (stand it on the cobbles behind the name). Prints flat on its bottom, no supports: the standing letters are
vertical walls, the side quote is a 0.8 mm emboss.
Every number is an argument; see --help (after the --)."""
import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ap = argparse.ArgumentParser(prog="blender_round_base.py")
ap.add_argument("--name", required=True, help="standing letters across the front")
ap.add_argument("--side", default="", help="quote embossed round the side wall (empty = none)")
ap.add_argument("--out", required=True)
ap.add_argument("--diameter", type=float, default=90.0)
ap.add_argument("--height", type=float, default=16.0, help="cylinder height, mm (without the top relief)")
ap.add_argument("--name-size", type=float, default=9.0, help="ink height of the standing letters (max; shrinks to fit)")
ap.add_argument("--name-thick", type=float, default=3.0, help="front-to-back thickness of the standing letters (>= 2.5)")
ap.add_argument("--name-y", type=float, default=0.42, help="name line position, fraction of the radius in front of centre")
ap.add_argument("--side-size", type=float, default=5.0, help="cap height of the side quote")
ap.add_argument("--side-raise", type=float, default=0.8, help="how far the quote stands off the wall")
ap.add_argument("--font", default=None, help="TTF/OTF file; default: a bold system font")
ap.add_argument("--cobble", type=float, default=7.0, help="cobble size, mm")
ap.add_argument("--render", action="store_true", help="also render OUT/preview.png (Cycles, plain studio sweep)")
ap.add_argument("--colors", default="#8C979D,#BB1E10,#F1ECE1", help="preview colours body,name,side")
g = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

R, H = g.diameter / 2, g.height
RIM_W, RIM_H, COB_H, GAP, SINK = 5.0, 2.6, 1.2, 0.8, 0.3
os.makedirs(g.out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def font():
    for p in ([g.font] if g.font else []) + [r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                                              "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]:
        if p and os.path.exists(p):
            return bpy.data.fonts.load(p)
    return None                                              # Blender's built-in font


FONT = font()


def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    return ob


def text_mesh(txt, size, depth):
    """text -> closed mesh lying in XY (letters upright in +Y), extruded +-depth/2 in Z, ink centred on the origin"""
    cu = bpy.data.curves.new("t", "FONT"); cu.body = txt; cu.size = size; cu.extrude = depth / 2
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.resolution_u = 6
    if FONT:
        cu.font = FONT
    ob = bpy.data.objects.new("t", cu); scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob); bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.triangulate(bm, faces=bm.faces)
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]
    c = Vector(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, 0))
    for v in bm.verts:
        v.co -= c
    return bm, max(xs) - min(xs), max(ys) - min(ys)


def prism(bm, pts, z0, z1, bevel=0.3):
    """closed prism over the 2D outline pts (counter-clockwise), from z0 to z1, top edges bevelled"""
    one = bmesh.new()
    f = one.faces.new([one.verts.new((x, y, z0)) for x, y in pts])
    ext = bmesh.ops.extrude_face_region(one, geom=[f])
    for v in ext["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z = z1
    bmesh.ops.recalc_face_normals(one, faces=one.faces)
    top = [e for e in one.edges if all(v.co.z > z1 - 1e-6 for v in e.verts)]
    bmesh.ops.bevel(one, geom=top, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(one, faces=one.faces)
    me = bpy.data.meshes.new("s"); one.to_mesh(me); one.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def sector(bm, a, b, t0, t1, z0, z1, bevel=0.3):
    """annular-sector stone (inner a, outer b, angles t0..t1) leaving a constant GAP to its neighbours"""
    m = max(2, int((t1 - t0) * b / 1.5))
    ta0, ta1 = t0 + GAP / 2 / a, t1 - GAP / 2 / a
    tb0, tb1 = t0 + GAP / 2 / b, t1 - GAP / 2 / b
    pts = [(b * math.cos(tb0 + (tb1 - tb0) * i / m), b * math.sin(tb0 + (tb1 - tb0) * i / m)) for i in range(m + 1)]
    pts += [(a * math.cos(ta1 - (ta1 - ta0) * i / m), a * math.sin(ta1 - (ta1 - ta0) * i / m)) for i in range(m + 1)]
    prism(bm, pts, z0, z1, bevel)


def poly_area(q):
    return 0.5 * abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1])))


def clip_circle(q, r, n=128):
    """Sutherland-Hodgman: convex polygon q (CCW) clipped by a circle of radius r (as an n-gon)"""
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        ax, ay, bx, by = r * math.cos(a), r * math.sin(a), r * math.cos(b), r * math.sin(b)
        inside = lambda p: (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= 0
        out = []
        for j in range(len(q)):
            p0, p1 = q[j - 1], q[j]
            if inside(p1):
                if not inside(p0):
                    out.append(cross(p0, p1, ax, ay, bx, by))
                out.append(p1)
            elif inside(p0):
                out.append(cross(p0, p1, ax, ay, bx, by))
        q = out
        if not q:
            break
    return q


def cross(p0, p1, ax, ay, bx, by):
    dx, dy, ex, ey = p1[0] - p0[0], p1[1] - p0[1], bx - ax, by - ay
    t = ((ax - p0[0]) * ey - (ay - p0[1]) * ex) / (dx * ey - dy * ex)
    return (p0[0] + t * dx, p0[1] + t * dy)


def boolean(target, cutter, op):
    mod = target.modifiers.new("b", "BOOLEAN"); mod.operation = op; mod.object = cutter
    try:
        mod.solver = "MANIFOLD"
    except TypeError:
        mod.solver = "EXACT"
    me = bpy.data.meshes.new_from_object(target.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    target.modifiers.remove(mod); old = target.data; target.data = me; bpy.data.meshes.remove(old)


# 1. body: cylinder + brick rim + cobbles, one union
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=256, radius1=R, radius2=R, depth=H)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, H / 2))
body = mesh_obj("body", bm)
tiles = bmesh.new()
nb = max(12, round(2 * math.pi * R / 9.0))
for i in range(nb):
    sector(tiles, R - RIM_W, R - 0.4, 2 * math.pi * i / nb, 2 * math.pi * (i + 1) / nb, H - 0.1, H + RIM_H, 0.5)
r1 = R - RIM_W - GAP / 2                                       # one ring of radial pavers inside the rim
n1 = max(8, round(2 * math.pi * (r1 - g.cobble / 2) / g.cobble))
for i in range(n1):
    sector(tiles, r1 - g.cobble, r1, 2 * math.pi * (i + 0.5) / n1, 2 * math.pi * (i + 1.5) / n1, H - 0.1, H + COB_H, 0.35)
rin, c = r1 - g.cobble - GAP / 2, g.cobble                     # square stones, running bond, only whole stones
nrow = int(2 * rin / c) + 2
for j in range(-nrow, nrow + 1):
    y0 = j * c
    sh = (j % 2) * c / 2
    for i in range(-nrow, nrow + 1):
        x0 = i * c + sh
        q = [(x0 + GAP / 2, y0 + GAP / 2), (x0 + c - GAP / 2, y0 + GAP / 2), (x0 + c - GAP / 2, y0 + c - GAP / 2),
             (x0 + GAP / 2, y0 + c - GAP / 2)]
        q = clip_circle(q, rin)                                # edge stones cut to the circle; slivers dropped
        if len(q) >= 3 and poly_area(q) > 0.3 * (c - GAP) ** 2:
            prism(tiles, q, H - 0.1, H + COB_H, 0.35)
tob = mesh_obj("tiles", tiles)
boolean(body, tob, "UNION"); bpy.data.objects.remove(tob)

# 2. standing name: upright letters across the front, bottom sunk SINK into the body top, shrunk to fit the chord
inner = R - RIM_W - 1.0
yc = -g.name_y * R
bmn, w, h = text_mesh(g.name, g.name_size, g.name_thick)
half_chord = math.sqrt(max(inner ** 2 - (abs(yc) + g.name_thick / 2) ** 2, 1.0))
s = min(g.name_size / h, 2 * half_chord * 0.95 / w)   # cap height = --name-size unless the chord is too short
bmesh.ops.scale(bmn, vec=(s, s, 1), verts=bmn.verts)
bmesh.ops.rotate(bmn, verts=bmn.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "X"))
bmesh.ops.translate(bmn, verts=bmn.verts, vec=(0, yc, H + COB_H - 0.4 + h * s / 2))   # stands ON the cobbles, 0.4 mm in
name = mesh_obj("name", bmn)
boolean(body, name, "DIFFERENCE")                              # pocket = plug: the two share faces, no overlap

# 3. side quote: text bent round the wall (arc length = x), sunk 0.5 mm, standing side_raise proud
parts = [("body", body), ("name", name)]
if g.side:
    sink = 0.5
    bms, w2, h2 = text_mesh(g.side, g.side_size, g.side_raise + sink)
    if w2 > math.pi * R * 1.6:
        sc = math.pi * R * 1.6 / w2; bmesh.ops.scale(bms, vec=(sc, sc, 1), verts=bms.verts)
    bmesh.ops.subdivide_edges(bms, edges=[e for e in bms.edges if e.calc_length() > 1.0], cuts=3, use_grid_fill=False)
    bmesh.ops.triangulate(bms, faces=bms.faces)
    zc = H * 0.45
    for v in bms.verts:                                        # x -> angle, z (depth) -> radius, y -> height
        th = v.co.x / R
        r = R + (g.side_raise - sink) / 2 + v.co.z
        v.co = Vector((r * math.sin(th), -r * math.cos(th), zc + v.co.y))
    side = mesh_obj("side", bms)
    boolean(body, side, "DIFFERENCE")
    parts.append(("side", side))

# 4. export one STL per colour
for nm, ob in parts:
    for o in scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.wm.stl_export(filepath=os.path.join(g.out, nm + ".stl"), export_selected_objects=True, ascii_format=False,
                          global_scale=1.0, apply_modifiers=True)
    print(f"{nm}: {len(ob.data.polygons)} faces, size {tuple(round(d, 2) for d in ob.dimensions)} mm")

# 5. optional preview render: plain light studio sweep (no props), GPU if there is one
if g.render:
    def srgb(hx):
        return [((int(hx[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (1, 3, 5)]
    for (nm, ob), hx in zip(parts, g.colors.split(",")):
        m = bpy.data.materials.new(nm); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*srgb(hx), 1)
        b.inputs["Roughness"].default_value = 0.45; ob.data.materials.clear(); ob.data.materials.append(m)
        for pg in ob.data.polygons:
            pg.material_index = 0; pg.use_smooth = False
    bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 0, 0))
    sweep = bpy.context.object; m = bpy.data.materials.new("sweep"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.7, 0.7, 0.72, 1); sweep.data.materials.append(m)
    world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.9, 0.92, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.12
    ld = bpy.data.lights.new("key", "AREA"); ld.energy = 2.5e5 * (R / 45) ** 2; ld.size = 6 * R
    lo = bpy.data.objects.new("key", ld); scene.collection.objects.link(lo); lo.location = (-2 * R, -3 * R, 4 * R)
    lo.rotation_euler = (math.radians(40), 0, math.radians(-30))
    cd = bpy.data.cameras.new("cam"); cd.lens = 85; cd.clip_end = 100000
    cam = bpy.data.objects.new("cam", cd); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (0, -6.2 * R, 3.0 * R)
    cam.rotation_euler = (Vector((0, 0, H * 0.6)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "CYCLES"; scene.cycles.samples = 96; scene.cycles.use_denoising = True
    try:
        pref = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "METAL"):
            try:
                pref.compute_device_type = kind; pref.get_devices()
                if any(d.type == kind for d in pref.devices):
                    for d in pref.devices:
                        d.use = True
                    scene.cycles.device = "GPU"; break
            except TypeError:
                continue
    except Exception as e:                                     # CPU is fine, just slower
        print("GPU setup failed:", e)
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1200
    scene.render.filepath = os.path.join(g.out, "preview.png")
    bpy.ops.render.render(write_still=True)
    print("render ->", scene.render.filepath)
