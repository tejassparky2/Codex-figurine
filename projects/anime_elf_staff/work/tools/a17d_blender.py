"""A17d parts in Blender (owner: "make in Blender"): broad flat moon (2D crescent from two circles, extruded 3.5 mm,
0.6 mm bevel) and a bow (two folded ribbon loops 3.2 x 1.5 mm with open holes + round knot). Local frame from
a17d_frame.json (x = viewer's left, y = crescent up, z = crescent normal); writes moon.stl, loop_L.stl, loop_R.stl,
knot.stl in work/a17d_parts/ and tools/a17d_parts.blend (local only, never git).
    blender --background --python tools/a17d_blender.py   (cwd work/)"""
import bpy, bmesh, json, os, math
from mathutils import Matrix, Vector
fr = json.load(open("a17d_frame.json"))
os.makedirs("a17d_parts", exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def frame(origin):
    ex, ey, ez = Vector(fr["e_lat"]), Vector(fr["up_c"]), Vector(fr["n_c"])
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2], M[i][3] = ex[i], ey[i], ez[i], origin[i]
    return M
def export(obj, name):
    bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    for md in list(obj.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    obj.data.transform(MW[name]); obj.data.update()
    bpy.ops.wm.stl_export(filepath=os.path.abspath(f"a17d_parts/{name}.stl"), export_selected_objects=True, apply_modifiers=True)
MW = {}
# ---- moon
me = bpy.data.meshes.new("moon"); ob = bpy.data.objects.new("moon", me); bpy.context.collection.objects.link(ob)
bm = bmesh.new(); vs = [bm.verts.new((x, y, -1.75)) for x, y in fr["moon_poly"]]; face = bm.faces.new(vs)
bmesh.ops.recalc_face_normals(bm, faces=[face])
if face.normal.z > 0: face.normal_flip()
ext = bmesh.ops.extrude_face_region(bm, geom=[face]); nv = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
bmesh.ops.translate(bm, verts=nv, vec=(0, 0, 3.5)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = 0.6; bv.segments = 3; bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(40); bv.harden_normals = False
tri = ob.modifiers.new("tri", "TRIANGULATE")
MW["moon"] = frame(fr["O"])
# ---- bow loops: bezier ellipse, ribbon band 3.2 wide (curve extrude 1.6 along local z), solidify 1.5 inward
def loop(name, sg):
    bpy.ops.curve.primitive_bezier_circle_add(radius=1.0, location=(0, 0, 0)); c = bpy.context.active_object; c.name = name
    c.data.resolution_u = 24; c.data.extrude = 1.6; c.data.dimensions = "2D"; c.data.fill_mode = "NONE"
    c.scale = (4.8, 2.7, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.convert(target="MESH")
    c = bpy.context.active_object
    so = c.modifiers.new("solid", "SOLIDIFY"); so.thickness = 1.5; so.offset = -1.0; so.use_even_offset = True
    c.modifiers.new("tri", "TRIANGULATE")
    rot = Matrix.Rotation(math.radians(-12 * sg), 4, "Z")          # outer end slightly down
    MW[name] = frame(fr["K0p"]) @ rot @ Matrix.Translation((sg * (4.8 + 0.4), 0, 0))
    return c
lL = loop("loop_L", +1); lR = loop("loop_R", -1)
bpy.ops.mesh.primitive_uv_sphere_add(radius=2.2, segments=48, ring_count=24, location=(0, 0, 0)); kn = bpy.context.active_object; kn.name = "knot"
kn.modifiers.new("tri", "TRIANGULATE"); MW["knot"] = frame(fr["K0p"])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("tools/a17d_parts.blend"))
for o_, n_ in ((ob, "moon"), (lL, "loop_L"), (lR, "loop_R"), (kn, "knot")): export(o_, n_)
print("A17d blender parts written")
