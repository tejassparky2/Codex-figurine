"""A17z (owner on A17v: "Moon and ball not matching art"): moon = the art's TRACED crescent outline (moon_poly in a17z_frame.json)
extruded MOON_T and bevelled in Blender; ball = traced centre/radius, overlapping the band >= 0.8 mm. Rest as A17v (owner: "Or bild completely and perfectly with blender"): ONE axis, moon plane contains it (a17z_frame.json); turned neck = one lathe
(band, plain cylinder, crisp flat disc stack, waist) + an elliptical concave flare loft into the moon; join = Boolean UNION (exact) of
neck + flare + moon, VOXEL REMESH of that gold head, light smoothing ONLY in the join zone. Was A17u (owner a17s "half joined, not right pattern"): lathe = shaft seat + double band only; the rest is tools/a17z_join.py. A17s: A17r: the lathe neck stops at the cylinder top; ring, bead, groove, bell and the cup holding the moon are ONE smooth SDF piece (tools/a17z_cup.py). A17q: as A17p; the cup walls that hold the moon arc are added in tools/a17q_build.py. A17p (owner a17o: "See how stick is joined to moon"): no boss blend (moon is its own crescent again); the stick ends in ONE turned
profile: cup/ferrule the moon arc sits into, bell, groove, bead, ring, cylinder, double band; widths/heights MEASURED from the ref
(tools/a17p_measure.py); moon +0.1 so the gold neck = 4.17 D like the ref. Was A17o: moon +1.9 (staff 143.0); gold boss blended into the moon bottom is made by tools/a17o_boss.py (SDF smooth union); neck under it = collar ring, fat bead, ring, cylinder, double band. Was A17n (owner circles a17m + coordinator ref crop, units of shaft D = 4): slim soft neck (dome out of the moon, one round bead, ring, long cylinder r 2.3, double rounded band), moon +1.0 mm; ribbon tied round the moon bottom-left arc, knot under it, two thin tails (3.4 wide, left one longer). From A17m (owner circles on A17k): neck = silhouette TRACED from the ref (a17m_trace_neck.py), smooth rounded collar under the moon, double ring band at the bottom; wider strap loop; two broad longer tails with angled cut ends, 0.8 mm apart at the knot (knot r 2.1 covers the tops), no tail root. From A17k: the two tail tops fused into one rounded root under the knot (no 0.06 mm slot, no pointed tip). From A17j: neck top = collar block / thin ring / rounded bulb / thin ring (ref); flat strap band (3.0 x 1.2) looped over the moon base on the left; knot r 1.6; tails gathered into the knot. From A17i: ref neck (rounded gold collar under the moon, one ring step, long slim plain cylinder r 2.6, one ring band + step at the shaft); ribbon = narrow red strap looped over the moon base + small knot on the viewer's left, no wrap. From A17h: orb back IN the cradle, sunk ORB_DEEP into the moon inner edge (clear crossing angle), no orb stem, orb 140 segments like the moon arcs. From A17g: no slanted stem (moon sits in the block top, buried >= 1 mm), orb 0.3 mm clear of the moon inner edge (no tangent slivers), from A17f: ref neck (turned gold baluster + red ribbon wrap with a small side knot, no loop bow), orb sunk 0.5 into the moon, cap plug r 1.1 (no 0.4 wall). From A17e (soft look: plump lens moon, upright rounded bow loops, rounded S tails, no ring segment) from A17d. A17d wand, fully DESIGNED in Blender (owner: "make in Blender ... like the stone-letter base ... make sure hand fits").
One parametric bpy script: every size is a named number below, every part a primitive / extruded outline, placed in the
staff frame (a2c_frame.json: axis m + t d, U = body side, B) and the moon/bow frame (a17z_frame.json). No Tripo mesh.
One STL per PART in work/a17z_parts/ (+ parts.json with colour per part); a17d_build.py unions them with Manifold
(pocket = plug: red parts minus gold), cuts the key notch, labels by part and runs the fit checks.
    blender --background --factory-startup --python tools/a17d_wand.py      (cwd work/)"""
import bpy, bmesh, json, math, os
PRM = json.load(open('a17z_prof.json'))   # profile numbers (iterated by tools/a17p_measure.py)
from mathutils import Matrix, Vector
G = json.load(open("a2c_frame.json")); FR = json.load(open("a17z_frame.json"))
# ---------------- every size (mm, t = position along the staff axis) ----------------
ROD_R = 2.0            # rod in the sockets (sockets 2.15 = 4.3 mm)
SHAFT_R = 2.25         # visible shaft above the upper fist (as A17b/c)
T_TIP = G["t_tip"]     # -53.57: bottom end
T_SEAT = G["t_seat"]   # 26.22: landing on the upper fist
LEN = 141.94
CAP_L = 0.05 * LEN; CAP_GROOVE_R = 1.7; CAP_RING = (3.6, 4.6)      # gold cap: dome + one raised ring between grooves
CAP_PLUG_R = 1.1       # A17f: red wall round the plug 0.9 mm (A17e r 1.6 left 0.4)
ORB_DEEP = float(os.environ.get('ORB_DEEP', '0.9'))   # A17h: orb overlaps the moon inner edge by this (mm, mid-plane)
ORB_SINK = 0.5         # A17f: orb 0.5 mm deeper into the moon cradle (thin sliver at the contact)
# A17f turned neck (owner ref): (r, t) profile from the shaft top up; rounded corners NECK_FIL
# A17i neck (owner circles a17h + ref): (r, t), from the shaft top (49.85) up; corners rounded NECK_FIL
import math as _m
# A17k neck top (owner circle on the ref): funnel under the moon + a stack of 3 turned beads with grooves r 2.3
# A17n neck (ref crop x4, sizes in shaft diameters D = 4 mm, heights x0.80 to fit 49.85 -> moon bottom 67.2): every part a smooth curve
def arcband(t0, t1, r_in, r_out, n=12):          # fully rounded bead/ring: half-ellipse bulge from r_in to r_out over t0..t1
    return [(r_in + (r_out - r_in) * math.sin(math.pi * k / n), t0 + (t1 - t0) * k / n) for k in range(n + 1)]
def bell(t0, t1, r0, r1, n=10):                  # convex flare from r0 at t0 up to r1 at t1
    return [(r0 + (r1 - r0) * math.sin(math.pi / 2 * k / n), t0 + (t1 - t0) * k / n) for k in range(1, n + 1)]
P = PRM
T0 = P["ring_t0"]; MB = P["mb"]
NP_ = ([(P["band_base"], P["band_t0"])] + arcband(P["band_t0"], P["band_mid"], P["band_base"], P["band_r1"])[1:] + arcband(P["band_mid"], P["band_t1"], P["band_base"], P["band_r2"])[1:]
       + [(P["cyl_r"], P["band_t1"] + 0.3), (P["cyl_r"], T0)])
for a_, b_, r0_, r1_, kind_ in P["discs"]:                       # flat disc stack read off the ref (heights above the cylinder top T0)
    if kind_ == "flare": NP_ += [(r0_ + (r1_ - r0_) * (k / 10) ** 2, T0 + a_ + (b_ - a_) * k / 10) for k in range(1, 11)]
    else: NP_ += [(r0_, T0 + a_), (r1_, T0 + b_)]
NP_ += [(P["core_r"], T0 + P["discs"][-1][1]), (P["core_r"], MB + 0.5)]
NECK_PROF = [(0.0, 49.0), (1.2, 49.0), (1.2, 49.80), (2.35, 49.80)] + NP_ + [(0.0, MB + 0.5)]   # gold seat 0.05 below the red shaft top, 0.1 proud (no coincident walls)
NECK_FIL = P['neck_fil']; NECK_BANDS = ()
STRAP_X, STRAP_IN, STRAP_W, STRAP_T = P['strap_x'], 1.6, 3.4, 1.2   # A17v: loop beyond the flare's reach      # A17n: narrow loop (0.85 D) round the moon's bottom-left arc, left of the neck      # A17m: as wide as the tails, reaches 2.4 mm up the moon face (readable from the front)      # A17j strap: flat band (as wide/thick as the tails) looped round the moon base rim at crescent x STRAP_X
KNOT2_R, KNOT2_UNDER = 2.05, 1.3                    # A17n: knot (about 1 D) just under the moon's lower-left rim, at the strap                  # knot r 1.6 under the strap, against the bulb/collar on the left
RING = False          # A17e: no ring segment (showed above the upper fist); the shaft shoulder (r 2.0 -> 2.25) on the landing is the stop
T_COLLAR = 88.37 - 0.27 * LEN; COLLAR_R, COLLAR_H = 2.95, 1.5         # gold collar band at 0.27
T_FLARE, FLARE_R, FLARE_H = 54.2, 3.1, 1.8                            # gold flare band
BULGES = ((58.6, 2.75, 0.85), (61.3, 2.55, 0.75))                     # gold neck rings (t, major R, minor r)
T_NTOP = 62.8; NECK_R = 2.25                                           # gold neck cylinder T_COLLAR..T_NTOP
STEM_R, OSTEM_R = 2.0, 1.4                                             # neck->moon stem, moon->orb stem
MOON_T, MOON_BEV, MOON_SEG = 3.6, 1.7, 10   # A17z: near half-round edge (owner art: rounded gold casting)               # lens section: rim edges rounded 1.25 mm                                            # broad flat moon: thickness, bevel
KNOT_R = 2.3; LOOP_R, LOOP_r, LOOP_SX, LOOP_SY, LOOP_SZ, LOOP_DOWN = 3.2, 0.85, 1.3, 1.0, 1.2, 16.0   # bow: torus loops facing the viewer
TAILS = ((28.0, 3.0, 0.0, -1.15), (21.0, 5.0, 0.6, 1.15))   # A17n: left one longer (~7 D below the knot), 0.8 mm apart in depth at the knot
TAIL_W0, TAIL_W1, TAIL_T, NOTCH, PRONG, TAIL_BEV, TAIL_S = 3.4, 3.2, 1.5, 1.6, 0.8, 0.55, 1.2   # A17n: thin tails 0.85 D   # A17m: broad tails
TAIL_CUT = 2.2                                                         # angled cut end: one bottom corner 2.2 mm higher   # rounded edges, S amplitude
# -------------------------------------------------------------------------------------
m, d, U, B = (Vector(G[k]) for k in ("m", "d", "U", "B"))
O = Vector(FR["O"]); RORB = FR["R_ORB"]; EL, UPC, NC, NF, K0 = (Vector(FR[k]) for k in ("e_lat", "up_c", "n_c", "n_f", "K0p"))
MOON_UP = PRM['moon_up']; O = O + d * MOON_UP          # A17n: moon + orb 1.0 mm up for the longer ref neck (length +1.0)
os.makedirs("a17z_parts", exist_ok=True)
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
    seg = 96 if abs(r - ROD_R) < 1e-6 else 160          # the rod keeps 96 (same polygon as A2c sockets/coupon)
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=t1 - t0, location=(0, 0, (t0 + t1) / 2)); ob = bpy.context.active_object; ob.name = name
    finish(ob, AX(0), colour)
def seg_cyl(name, p, q, r, colour):          # cylinder between two world points
    v = q - p; L = v.length; z = v.normalized(); x = z.orthogonal().normalized(); y = z.cross(x)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=L, location=(0, 0, L / 2)); ob = bpy.context.active_object; ob.name = name
    finish(ob, M4(x, y, z, p), colour)
def sphere(name, c, r, colour):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=r); ob = bpy.context.active_object; ob.name = name
    finish(ob, M4(Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), c), colour)
def prism(name, pts, z0, z1, M, colour, bevel=0.0, segs=3, rim_only=False):
    me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bm = bmesh.new(); vs = [bm.verts.new((x, y, z0)) for x, y in pts]; f = bm.faces.new(vs); bmesh.ops.recalc_face_normals(bm, faces=[f])
    if f.normal.z > 0: f.normal_flip()
    ex = bmesh.ops.extrude_face_region(bm, geom=[f]); nv = [g for g in ex["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(0, 0, z1 - z0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if rim_only:                       # bevel only the rim edges of the two caps (outline corners stay sharp)
        bw = bm.edges.layers.float.get("bevel_weight_edge") or bm.edges.layers.float.new("bevel_weight_edge")
        for e in bm.edges:
            zs = [v.co.z for v in e.verts]; e[bw] = 1.0 if abs(zs[0] - zs[1]) < 1e-6 else 0.0
    bm.to_mesh(me); bm.free()
    if bevel > 0:
        bv = ob.modifiers.new("bev", "BEVEL"); bv.width = bevel; bv.segments = segs; bv.use_clamp_overlap = True
        if rim_only: bv.limit_method = "WEIGHT"; bv.use_clamp_overlap = False   # clamp shrank the rim bevel to ~0.1 mm (short outline edges)
        else: bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(30)
    finish(ob, M, colour)
# ---- rod + shaft (red), cap (gold)
cyl("rod", ROD_R, T_TIP + CAP_L, T_SEAT + 0.5, "red")      # touches the cap top: no coincident walls
# shaft: lathe (same 160-gon phase as the neck), below
cyl("cap_core", CAP_GROOVE_R, T_TIP + ROD_R, T_TIP + CAP_L, "gold")
cyl("cap_ring", ROD_R, T_TIP + CAP_RING[0], T_TIP + CAP_RING[1], "gold")
cyl("cap_top", ROD_R, T_TIP + 5.2, T_TIP + CAP_L, "gold")
cyl("cap_plug", CAP_PLUG_R, T_TIP + CAP_L - 0.5, T_TIP + CAP_L + 1.5, "gold")   # joins the cap to the rod (pocket = plug)
# ---- ring stop sectors (red), notch cut later in Manifold
prof = G["collar_profile"]
def allowed(a):
    best = min(prof, key=lambda q: abs(((q[0] - a) + 180) % 360 - 180)); return best[1]
pts = [(0.0, 0.0)] + [(allowed(a) * math.cos(math.radians(a)), allowed(a) * math.sin(math.radians(a))) for a in [-25.0 + i * 45.0 / 24 for i in range(25)]]
if RING: prism("ring", pts, 0.0, 0.6, AX(T_SEAT), "red")
# ---- gold neck
def fillet(P, f, n=5):
    out = [P[0]]
    for i in range(1, len(P) - 1):
        p0, p1, p2 = (Vector((x, y)) for x, y in (P[i - 1], P[i], P[i + 1]))
        a_, b_ = p1 + (p0 - p1).normalized() * min(f, (p0 - p1).length / 2), p1 + (p2 - p1).normalized() * min(f, (p2 - p1).length / 2)
        for k in range(n + 1):
            u = k / n; q = a_ * (1 - u) ** 2 + p1 * 2 * u * (1 - u) + b_ * u * u; out.append((q.x, q.y))
    return out + [P[-1]]
def lathe(name, prof, colour, steps=160):
    me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bm = bmesh.new(); inner = prof[1:-1]
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / steps), r * math.sin(2 * math.pi * k / steps), t)) for k in range(steps)] for r, t in inner]
    vb, vt = bm.verts.new((0, 0, prof[0][1])), bm.verts.new((0, 0, prof[-1][1]))
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(steps): bm.faces.new((r0[k], r0[(k + 1) % steps], r1[(k + 1) % steps], r1[k]))
    for k in range(steps): bm.faces.new((vb, rings[0][(k + 1) % steps], rings[0][k])); bm.faces.new((vt, rings[-1][k], rings[-1][(k + 1) % steps]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); finish(ob, AX(0), colour)
lathe("neck", NECK_PROF[:4] + fillet(NECK_PROF[3:], NECK_FIL)[1:], "gold")
lathe("shaft", [(0.0, T_SEAT), (SHAFT_R, T_SEAT), (SHAFT_R, 49.85), (0.0, 49.85)], "red")
# A17f cap: one revolved dome + low band (A17e sphere r 1.998 + cylinder r 2.0 left a 0.6 mm sliver ring)
lathe("cap_low", [(0.0, T_TIP)] + [(ROD_R * math.sin(math.pi / 2 * k / 24), T_TIP + ROD_R * (1 - math.cos(math.pi / 2 * k / 24))) for k in range(1, 25)] + [(ROD_R, T_TIP + 3.0), (0.0, T_TIP + 3.0)], "gold", steps=96)
for i, (tb, R_, r_) in enumerate(NECK_BANDS):
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r_, major_segments=160, minor_segments=32, location=(0, 0, tb)); ob = bpy.context.active_object; ob.name = "band%d" % i
    finish(ob, AX(0), "gold")
# ---- stems, orb, moon
bot = O + UPC * (FR["LIFT"] - FR["R_O"] + 3.0)
# A17g: no neck->moon stem (r 2.0 > half the 3.6 moon: it poked out of both moon faces)
o2 = Vector(FR['ball2d']); OC = O + EL * o2.x + UPC * o2.y      # A17z: traced ball centre (moved into the band to overlap >= 0.8 mm)
print("A17h orb centre (crescent 2D) %.2f %.2f" % (o2.x, o2.y))
json.dump(dict(OC=list(OC), o2=[o2.x, o2.y], ORB_DEEP=ORB_DEEP), open("a17z_orb.json", "w"))
# A17h: no orb stem (the orb is fused into the moon cradle)
bpy.ops.mesh.primitive_uv_sphere_add(segments=140, ring_count=70, radius=RORB); ob = bpy.context.active_object; ob.name = "orb"
finish(ob, M4(Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), OC), "red")
# A17z: hidden gold pin from the bottom of the inner arc up into the ball (the ball rests there; contact shadow in the art)
_pd = FR["pin_dir2d"]; _pdw = (EL * _pd[0] + UPC * _pd[1]).normalized(); PIN_R = 0.7; _g = -0.48; _top = OC; _bot = OC + _pdw * (RORB + _g + 1.5)   # A17z: pin toward the bottom-left contact
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=PIN_R, depth=(_top - _bot).length); ob = bpy.context.active_object; ob.name = "pin"
_ez = (_top - _bot).normalized(); _ex = EL - _ez * EL.dot(_ez); _ex.normalize(); _ey = _ez.cross(_ex)
finish(ob, M4(_ex, _ey, _ez, (_top + _bot) / 2), "gold"); print("A17z pin r %.1f, gap under the ball %.2f mm, length %.2f" % (PIN_R, _g, (_top - _bot).length))
# lens moon: lofted crescent rings, each ring = outer circle (R_O - delta) minus inner circle (R_I + delta), so the
# section is rounded (radius MOON_BEV) while the outline tips stay sharp
def ring(delta, N=140):
    cO, cI = Vector((0, FR["LIFT"])), Vector((FR["DX"], FR["C"])); ro, ri_ = FR["R_O"] - delta, FR["R_I"] + delta
    dv = cI - cO; dd = dv.length; a = (ro * ro - ri_ * ri_ + dd * dd) / (2 * dd); h = math.sqrt(max(ro * ro - a * a, 1e-9))
    pm = cO + dv * (a / dd); q = Vector((-dv.y, dv.x)) / dd; A_, B_ = pm + q * h, pm - q * h
    tR, tL = (A_, B_) if A_.x < B_.x else (B_, A_)
    def arc(c, r, p0, p1, n):
        a0, a1 = math.atan2(p0.y - c.y, p0.x - c.x), math.atan2(p1.y - c.y, p1.x - c.x)
        for a1_ in (a1, a1 + 2 * math.pi, a1 - 2 * math.pi):
            qs = [a0 + (a1_ - a0) * k / (n - 1) for k in range(n)]
            if any(abs(((qq + math.pi / 2) + math.pi) % (2 * math.pi) - math.pi) < 0.05 for qq in qs): return [(c.x + r * math.cos(qq), c.y + r * math.sin(qq)) for qq in qs]
    return arc(cO, ro, tR, tL, N) + arc(cI, ri_, tL, tR, N)[1:-1]
# A17z moon: smoothed traced outline with a near half-round edge: loft of inset rings (tools/a17z_rings.py, a17z_moon_rings.json)
RG = json.load(open("a17z_moon_rings.json"))["rings"]
me = bpy.data.meshes.new("moon"); ob = bpy.data.objects.new("moon", me); bpy.context.collection.objects.link(ob)
bm = bmesh.new(); LV = []
for k in range(len(RG) - 1, -1, -1): LV.append([bm.verts.new((x, y, -RG[k]["z"])) for x, y in RG[k]["pts"]])
for k in range(len(RG)): LV.append([bm.verts.new((x, y, RG[k]["z"])) for x, y in RG[k]["pts"]])
n_ = len(LV[0])
for a, b in zip(LV[:-1], LV[1:]):
    for k in range(n_): bm.faces.new((a[k], a[(k + 1) % n_], b[(k + 1) % n_], b[k]))
bm.faces.new(list(reversed(LV[0]))); bm.faces.new(LV[-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
print("A17z moon loft: %d verts, %d rings" % (len(me.vertices), len(LV)))
finish(ob, CRES, "gold")
# ---- bow: knot + two folded ribbon loops (band LOOP_W wide, LOOP_T thick, open hole)
ELp = (EL - d * EL.dot(d)).normalized()
_c = Vector((0.0, FR["LIFT"])); _y = _c.y - math.sqrt(FR["R_O"] ** 2 - STRAP_X ** 2); _rim = Vector((STRAP_X, _y)); _out = (_rim - _c).normalized()
_k = _rim + _out * KNOT2_UNDER; KN = O + EL * _k.x + UPC * _k.y        # A17n knot centre: under the rim at the strap
sphere("knot", KN, KNOT2_R, "red")
cO2 = Vector((0.0, FR["LIFT"])); yr = cO2.y - math.sqrt(FR["R_O"] ** 2 - STRAP_X ** 2); rim = Vector((STRAP_X, yr)); nin = (cO2 - rim).normalized()
sc = rim + nin * STRAP_IN; tng = Vector((-nin.y, nin.x))                 # strap centre (inside the rim) and rim tangent, crescent 2D
SC = O + EL * sc.x + UPC * sc.y; TG = (EL * tng.x + UPC * tng.y).normalized(); NO = -(EL * nin.x + UPC * nin.y).normalized()
A_, B_ = STRAP_IN + STRAP_T / 2 + 0.05, MOON_T / 2 + STRAP_T / 2 - 0.35   # A17z: strap 0.35 mm into the rounded moon faces (A17y crease: 2 thin faces)   # path ellipse: round the rim (NO) and hugging both moon faces (NC)
me = bpy.data.meshes.new("strap"); ob = bpy.data.objects.new("strap", me); bpy.context.collection.objects.link(ob); bm = bmesh.new()
NP, NS = 96, 28; secs = []
for k in range(NP):
    th = 2 * math.pi * k / NP; P = Vector((A_ * math.cos(th), B_ * math.sin(th), 0)); nn = Vector((math.cos(th) / A_, math.sin(th) / B_, 0)).normalized()
    ring_ = []
    for q in range(NS):
        ph = 2 * math.pi * q / NS; cx, cy = math.cos(ph), math.sin(ph)
        w_ = STRAP_W / 2 * math.copysign(abs(cx) ** 0.35, cx); h_ = STRAP_T / 2 * math.copysign(abs(cy) ** 0.6, cy)
        ring_.append(bm.verts.new(P + nn * h_ + Vector((0, 0, w_))))
    secs.append(ring_)
for k in range(NP):
    a0, a1 = secs[k], secs[(k + 1) % NP]
    for q in range(NS): bm.faces.new((a0[q], a1[q], a1[(q + 1) % NS], a0[(q + 1) % NS]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
finish(ob, M4(NO, NC, TG, SC), "red")                                   # band loops round the moon base: front face, under the rim, back face
qk = KN - m; print("A17n knot t %.2f r %.2f; strap centre t %.2f r %.2f" % (qk.dot(d), (qk - d * qk.dot(d)).length, (SC - m).dot(d), ((SC - m) - d * (SC - m).dot(d)).length))
# ---- tails: flat ribbons with a V notch, hanging (world -z) and drifting to the viewer's left, top buried in the knot
zW = Vector((0, 0, 1.0)); TENDS = []
for i, (L_, drift, x0, back) in enumerate(TAILS):
    top = KN + ELp * x0 + zW * 0.0 - NF * back; botc = top - zW * L_ + EL * drift   # A17f: tops buried >= 1.5 mm in the knot/wrap
    ld = (top - botc).normalized(); w = EL - ld * EL.dot(ld); w.normalize(); n = w.cross(ld)
    Lt = (top - botc).length; NS = 40
    def sx(y): return TAIL_S * math.sin(2 * math.pi * y / Lt) * (1 - y / Lt) * (1 if i == 0 else -1)
    def hw(y):
        g_ = min(max((y - (Lt - 3.0)) / 3.0, 0.0), 1.0); g_ = g_ * g_ * (3 - 2 * g_)       # A17j: top 3 mm gathered into the knot (no square tops)
        return (TAIL_W1 + (TAIL_W0 - TAIL_W1) * y / Lt) / 2 * (1 - 0.7 * g_)
    right = [(sx(y) + hw(y), y) for y in [Lt * k / NS for k in range(NS + 1)]]
    left = [(sx(y) - hw(y), y) for y in [Lt * k / NS for k in range(NS, -1, -1)]]
    TENDS.append(list(botc))
    cr, cl = (TAIL_CUT, 0.0) if i == 0 else (0.0, TAIL_CUT)
    right = [(sx(y) + hw(y), y) for y in [cr + (Lt - cr) * k / NS for k in range(NS + 1)]]
    left = [(sx(y) - hw(y), y) for y in [cl + (Lt - cl) * k / NS for k in range(NS, -1, -1)]]
    pts = right + left                                                 # A17m: angled cut end (no V notch)
    prism("tail%d" % i, pts, -TAIL_T / 2, TAIL_T / 2, M4(w, ld, n, botc), "red", bevel=TAIL_BEV, segs=4, rim_only=True)
# A17m: no tail root (tails 0.8 mm apart, tops inside the knot)
# ---- A17v flare: elliptical concave loft from the collar waist up into the moon (wide along the arc, moon-thick front/back)
tw = T0 + PRM["discs"][-1][1] - 0.2; ttop = MB + 1.8; NR, NS_ = 128, 40
me = bpy.data.meshes.new("flare"); ob = bpy.data.objects.new("flare", me); bpy.context.collection.objects.link(ob); bm = bmesh.new(); rings = []
for k in range(NS_ + 1):
    u = k / NS_; t = tw + (ttop - tw) * u
    a_ = PRM["waist_r"] + (PRM["flare_top_a"] - PRM["waist_r"]) * u ** 2
    ub = min(1.0, (t - tw) / max(MB - tw, 0.1)); b_ = PRM["waist_r"] + (PRM["flare_b"] - PRM["waist_r"]) * (3 * ub ** 2 - 2 * ub ** 3)
    c_ = m + d * t
    rings.append([bm.verts.new(c_ + EL * (a_ * math.cos(2 * math.pi * j / NR)) + NC * (b_ * math.sin(2 * math.pi * j / NR))) for j in range(NR)])
for r0, r1 in zip(rings[:-1], rings[1:]):
    for j in range(NR): bm.faces.new((r0[j], r0[(j + 1) % NR], r1[(j + 1) % NR], r1[j]))
bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
finish(ob, M4(Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((0, 0, 0))), "gold")
# ---- A17v join: exact boolean UNION neck + flare into the moon, voxel remesh, smooth only near the join
moon = bpy.data.objects["moon"]
for nm in ("neck", "flare"):
    bpy.context.view_layer.objects.active = moon; bpy.ops.object.select_all(action="DESELECT"); moon.select_set(True)
    md = moon.modifiers.new("u_" + nm, "BOOLEAN"); md.operation = "UNION"; md.solver = "EXACT"; md.object = bpy.data.objects[nm]
    bpy.ops.object.modifier_apply(modifier=md.name); bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True); PARTS.pop(nm, None)
md = moon.modifiers.new("vr", "REMESH"); md.mode = "VOXEL"; md.voxel_size = PRM["remesh"]; bpy.ops.object.modifier_apply(modifier=md.name)
vg = moon.vertex_groups.new(name="join"); J = m + d * MB; tc = T0 + PRM["discs"][-1][1]
for v in moon.data.vertices:
    p_ = Vector(v.co); tt = (p_ - m).dot(d); w = max(0.0, min(1.0, 1.2 - (p_ - J).length / PRM["smooth_r"])) * max(0.0, min(1.0, (tt - tc) / 0.6))
    if w > 0: vg.add([v.index], w, "REPLACE")
md = moon.modifiers.new("sm", "SMOOTH"); md.factor = PRM["smooth_fac"]; md.iterations = PRM["smooth_it"]; md.vertex_group = "join"; bpy.ops.object.modifier_apply(modifier=md.name)
md = moon.modifiers.new("tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=md.name)
print("A17v gold head: %d faces" % len(moon.data.polygons))
json.dump(dict(ends=TENDS), open("a17z_tails.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("tools/a17z_wand.blend"))
for name in PARTS:
    bpy.ops.object.select_all(action="DESELECT"); bpy.data.objects[name].select_set(True)
    bpy.ops.wm.stl_export(filepath=os.path.abspath(f"a17z_parts/{name}.stl"), export_selected_objects=True, apply_modifiers=True)
json.dump(PARTS, open("a17z_parts/parts.json", "w"), indent=1); print("A17d parts:", len(PARTS))
