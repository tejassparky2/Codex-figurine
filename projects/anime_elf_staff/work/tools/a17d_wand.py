"""A17d wand, fully DESIGNED in Blender (owner: "make in Blender ... like the stone-letter base ... make sure hand fits").
One parametric bpy script: every size is a named number below, every part a primitive / extruded outline, placed in the
staff frame (a2c_frame.json: axis m + t d, U = body side, B) and the moon/bow frame (a17d_frame.json). No Tripo mesh.
One STL per PART in work/a17d_parts/ (+ parts.json with colour per part); a17d_build.py unions them with Manifold
(pocket = plug: red parts minus gold), cuts the key notch, labels by part and runs the fit checks.
    blender --background --factory-startup --python tools/a17d_wand.py      (cwd work/)"""
import bpy, bmesh, json, math, os
from mathutils import Matrix, Vector
G = json.load(open("a2c_frame.json")); FR = json.load(open("a17d_frame.json"))
# ---------------- every size (mm, t = position along the staff axis) ----------------
ROD_R = 2.0            # rod in the sockets (sockets 2.15 = 4.3 mm)
SHAFT_R = 2.25         # visible shaft above the upper fist (as A17b/c)
T_TIP = G["t_tip"]     # -53.57: bottom end
T_SEAT = G["t_seat"]   # 26.22: landing on the upper fist
LEN = 141.94
CAP_L = 0.05 * LEN; CAP_GROOVE_R = 1.7; CAP_RING = (3.6, 4.6)      # gold cap: dome + one raised ring between grooves
RING_H, RING_A = 0.6, (-25.0, 20.0)                                   # depth-stop ring sectors (behind the back wall)
T_COLLAR = 88.37 - 0.27 * LEN; COLLAR_R, COLLAR_H = 2.95, 1.5         # gold collar band at 0.27
T_FLARE, FLARE_R, FLARE_H = 54.2, 3.1, 1.8                            # gold flare band
BULGES = ((58.6, 2.75, 0.85), (61.3, 2.55, 0.75))                     # gold neck rings (t, major R, minor r)
T_NTOP = 62.8; NECK_R = 2.25                                           # gold neck cylinder T_COLLAR..T_NTOP
STEM_R, OSTEM_R = 2.0, 1.4                                             # neck->moon stem, moon->orb stem
MOON_T, MOON_BEV = 3.5, 0.6                                            # broad flat moon: thickness, bevel
KNOT_R = 2.2; LOOP_A, LOOP_B, LOOP_W, LOOP_T, LOOP_DOWN = 4.8, 2.7, 3.2, 1.5, 12.0   # bow
TAILS = ((25.0, 3.0, -0.6, 0.0), (28.0, 8.5, 1.2, 0.7))               # (length, drift left, start x, back) per tail
TAIL_W0, TAIL_W1, TAIL_T, NOTCH, PRONG = 3.2, 3.0, 1.5, 1.6, 0.7   # blunt prong ends 0.7 wide
# -------------------------------------------------------------------------------------
m, d, U, B = (Vector(G[k]) for k in ("m", "d", "U", "B"))
O = Vector(FR["O"]); RORB = FR["R_ORB"]; EL, UPC, NC, NF, K0 = (Vector(FR[k]) for k in ("e_lat", "up_c", "n_c", "n_f", "K0p"))
os.makedirs("a17d_parts", exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
PARTS = {}
def M4(ex, ey, ez, o):
    M = Matrix.Identity(4)
    for i in range(3): M[i][0], M[i][1], M[i][2], M[i][3] = ex[i], ey[i], ez[i], o[i]
    return M
AX = lambda t: M4(U, B, d, m + d * t)                     # staff frame at height t
CRES = M4(EL, UPC, NC, O); BOWF = M4(EL, UPC, NC, K0)
def finish(ob, M, colour):
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
    ob.modifiers.new("tri", "TRIANGULATE")
    for md in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    ob.data.transform(M @ ob.matrix_world); ob.matrix_world = Matrix.Identity(4); ob.data.update()
    PARTS[ob.name] = colour
def cyl(name, r, t0, t1, colour, seg=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=t1 - t0, location=(0, 0, (t0 + t1) / 2)); ob = bpy.context.active_object; ob.name = name
    finish(ob, AX(0), colour)
def seg_cyl(name, p, q, r, colour):          # cylinder between two world points
    v = q - p; L = v.length; z = v.normalized(); x = z.orthogonal().normalized(); y = z.cross(x)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r, depth=L, location=(0, 0, L / 2)); ob = bpy.context.active_object; ob.name = name
    finish(ob, M4(x, y, z, p), colour)
def sphere(name, c, r, colour):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r); ob = bpy.context.active_object; ob.name = name
    finish(ob, M4(Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), c), colour)
def prism(name, pts, z0, z1, M, colour, bevel=0.0):
    me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bm = bmesh.new(); vs = [bm.verts.new((x, y, z0)) for x, y in pts]; f = bm.faces.new(vs); bmesh.ops.recalc_face_normals(bm, faces=[f])
    if f.normal.z > 0: f.normal_flip()
    ex = bmesh.ops.extrude_face_region(bm, geom=[f]); nv = [g for g in ex["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(0, 0, z1 - z0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if bevel > 0:
        bv = ob.modifiers.new("bev", "BEVEL"); bv.width = bevel; bv.segments = 3; bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(40)
    finish(ob, M, colour)
# ---- rod + shaft (red), cap (gold)
cyl("rod", ROD_R, T_TIP + CAP_L, T_SEAT + 0.5, "red")      # touches the cap top: no coincident walls
cyl("shaft", SHAFT_R, T_SEAT, T_COLLAR + 0.2, "red")
sphere("cap_dome", m + d * (T_TIP + ROD_R), ROD_R * 0.999, "gold")
cyl("cap_core", CAP_GROOVE_R, T_TIP + ROD_R, T_TIP + CAP_L, "gold")
cyl("cap_low", ROD_R, T_TIP + ROD_R - 0.01, T_TIP + 3.0, "gold")
cyl("cap_ring", ROD_R, T_TIP + CAP_RING[0], T_TIP + CAP_RING[1], "gold")
cyl("cap_top", ROD_R, T_TIP + 5.2, T_TIP + CAP_L, "gold")
cyl("cap_plug", 1.6, T_TIP + CAP_L - 0.5, T_TIP + CAP_L + 1.0, "gold")   # joins the cap to the rod (pocket = plug)
# ---- ring stop sectors (red), notch cut later in Manifold
prof = G["collar_profile"]
def allowed(a):
    best = min(prof, key=lambda q: abs(((q[0] - a) + 180) % 360 - 180)); return best[1]
pts = [(0.0, 0.0)] + [(allowed(a) * math.cos(math.radians(a)), allowed(a) * math.sin(math.radians(a))) for a in [RING_A[0] + i * (RING_A[1] - RING_A[0]) / 24 for i in range(25)]]
prism("ring", pts, 0.0, RING_H, AX(T_SEAT), "red")
# ---- gold neck
cyl("neck", NECK_R, T_COLLAR, T_NTOP + 0.5, "gold")
cyl("collar", COLLAR_R, T_COLLAR - COLLAR_H / 2, T_COLLAR + COLLAR_H / 2, "gold")
cyl("flare", FLARE_R, T_FLARE, T_FLARE + FLARE_H, "gold")
for i, (tb, R_, r_) in enumerate(BULGES):
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r_, major_segments=96, minor_segments=24, location=(0, 0, tb)); ob = bpy.context.active_object; ob.name = "bulge%d" % i
    finish(ob, AX(0), "gold")
# ---- stems, orb, moon
bot = O + UPC * (FR["LIFT"] - FR["R_O"] + 3.0)
seg_cyl("stem", m + d * (T_NTOP - 0.5), bot, STEM_R, "gold")
seg_cyl("orb_stem", O - UPC * (RORB - 0.8), bot, OSTEM_R, "gold")
sphere("orb", O, RORB, "red")
prism("moon", FR["moon_poly"], -MOON_T / 2, MOON_T / 2, CRES, "gold", bevel=MOON_BEV)
# ---- bow: knot + two folded ribbon loops (band LOOP_W wide, LOOP_T thick, open hole)
sphere("knot", K0, KNOT_R, "red")
for sg, nm in ((1, "loop_L"), (-1, "loop_R")):
    bpy.ops.curve.primitive_bezier_circle_add(radius=1.0); c = bpy.context.active_object; c.name = nm
    c.data.resolution_u = 24; c.data.extrude = LOOP_W / 2; c.data.dimensions = "2D"; c.data.fill_mode = "NONE"; c.scale = (LOOP_A, LOOP_B, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); bpy.ops.object.convert(target="MESH"); c = bpy.context.active_object
    so = c.modifiers.new("solid", "SOLIDIFY"); so.thickness = LOOP_T; so.offset = -1.0; so.use_even_offset = True
    finish(c, BOWF @ Matrix.Rotation(math.radians(-LOOP_DOWN * sg), 4, "Z") @ Matrix.Translation((sg * (LOOP_A + 0.4), 0, 0)), "red")
# ---- tails: flat ribbons with a V notch, hanging (world -z) and drifting to the viewer's left, top buried in the knot
zW = Vector((0, 0, 1.0))
for i, (L_, drift, x0, back) in enumerate(TAILS):
    top = K0 + EL * x0 + zW * 2.0 - NF * back; botc = top - zW * L_ + EL * drift
    ld = (top - botc).normalized(); w = EL - ld * EL.dot(ld); w.normalize(); n = w.cross(ld)
    pts = [(-TAIL_W1 / 2, 0.0), (-TAIL_W1 / 2 + PRONG, 0.0), (0.0, NOTCH), (TAIL_W1 / 2 - PRONG, 0.0), (TAIL_W1 / 2, 0.0), (TAIL_W0 / 2, (top - botc).length), (-TAIL_W0 / 2, (top - botc).length)]
    prism("tail%d" % i, pts, -TAIL_T / 2, TAIL_T / 2, M4(w, ld, n, botc), "red", bevel=0.2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("tools/a17d_wand.blend"))
for name in PARTS:
    bpy.ops.object.select_all(action="DESELECT"); bpy.data.objects[name].select_set(True)
    bpy.ops.wm.stl_export(filepath=os.path.abspath(f"a17d_parts/{name}.stl"), export_selected_objects=True, apply_modifiers=True)
json.dump(PARTS, open("a17d_parts/parts.json", "w"), indent=1); print("A17d parts:", len(PARTS))
