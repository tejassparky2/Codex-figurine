"""selftest_owner_rules.py : the owner-rule checker must refuse what it is there to refuse (a small made-up U1 file, nothing sliced)."""
import json, sys, tempfile, zipfile; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import owner_rules as O
t = Path(tempfile.mkdtemp()); n = [0, 0]; O.OK = t / "ok.json"; R0 = json.loads(O.RULES.read_text(encoding="utf8")); O.RULES = t / "rules.json"
def check(s, ok): n[0] += 1; n[1] += bool(ok); print("  ok  " if ok else "  FAIL", s)
def rules(r): O.RULES.write_text(json.dumps({"rules": r}), encoding="utf8")
def box(x, y, w, k, T): return f";TYPE:{k}\nT{T}\nG1 X{x} Y{y}\n" + "".join(f"G1 X{a} Y{b} E.5\n" for a, b in ((x + w, y), (x + w, y + w), (x, y + w), (x, y)))
def gcode(name, tx, ty, wall):
    p = t / name; p.write_text("".join(f";LAYER_CHANGE\n;Z:{.2 + .16 * i:.2f}\n" + box(120, 100, 40, "Outer wall", 0) + box(tx, ty, 30, "Prime tower", wall(i)) for i in range(300))); return p
def mf(name, paint="8", **c):
    p = t / name; z = zipfile.ZipFile(p, "w"); z.writestr("Metadata/project_settings.config", json.dumps({"printer_model": "Snapmaker U1", "prime_tower_brim_width": "10", "filament_colour": ["#E6BAA8"], "enable_support": "1", "support_type": "tree(auto)", "support_top_z_distance": "0.2", "sparse_infill_pattern": "gyroid", "sparse_infill_density": "10%", "wall_loops": "3", **c}))
    z.writestr("3D/Objects/a.model", f'<triangles><triangle v1="0" v2="1" v3="2" paint_color="{paint}"/></triangles>'); z.close(); return p
A = [r for r in R0["rules"] if r["check"].startswith("auto:") and r["id"] in ("tower-behind", "tower-wall", "plate-corner", "infill-walls", "easy-supports", "size", "shelf-spools", "right-printer")]; rules(A)
st = lambda f, g, **k: {i: s for i, s, _ in O.judge(f, g, **k)[1]}
good = gcode("good.gcode", 30, 185, lambda i: 0); f = mf("X-130mm-U1.3mf")
check("a right file passes all 8 rules", set(st(f, good).values()) == {"OK"} and len(st(f, good)) == 8)
check("tower on the left is refused (saint v4)", st(f, gcode("left.gcode", 15, 150, lambda i: 0))["tower-behind"] == "FAIL" or st(f, gcode("l2.gcode", 15, 110, lambda i: 0))["tower-behind"] == "FAIL")
check("tower in the middle of the back edge is refused (wobble heads, 2026-12-30)", st(f, gcode("mid.gcode", 120, 185, lambda i: 0))["tower-behind"] == "FAIL")
check("tower in front is refused (kick girl)", st(f, gcode("front.gcode", 222, 40, lambda i: 0))["tower-behind"] == "FAIL")
check("tower at the tool docks is refused (beach couple)", st(f, gcode("dock.gcode", 30, 215, lambda i: 0))["tower-behind"] == "FAIL")
check("tower wall changing its spool is refused (saint v4)", st(f, gcode("wall.gcode", 30, 185, lambda i: 0 if i < 170 else 3))["tower-wall"] == "FAIL")
check("the glue-film corner is refused", st(f, gcode("corner.gcode", 200, 20, lambda i: 0))["plate-corner"] == "FAIL")
check("120 mm, 2 walls, an unknown spool and a tight support are refused", all(st(mf("X-120mm-U1.3mf", wall_loops="2", filament_colour=["#00FFC8"], support_top_z_distance="0.1"), good)[k] == "FAIL" for k in ("size", "infill-walls", "shelf-spools", "easy-supports")))
check("a base on the U1 is refused", st(mf("X-Base-U1.3mf"), good)["right-printer"] == "FAIL")
rules(A + [dict(id="new-rule", on="any", date="2026-12-27", words="w", rule="r", check="look")])
check("a new rule blocks the file at once, before a test for it exists", st(f, good)["new-rule"] == "LOOK")
sys.argv = ["x", "say", str(f), str(t / "a.json"), "new-rule=I looked and saw this"]; O.main(); check("answered: passes", st(f, good, answers=t / "a.json")["new-rule"] == "OK")
check("another paint: look again", st(mf("Y-130mm-U1.3mf", paint="4"), good, answers=t / "a.json")["new-rule"] == "LOOK")
check("no PASS = not sent", O.passed(f)); O.stamp(f, None); check("PASS = may be sent", not O.passed(f)); f.write_bytes(f.read_bytes() + b" "); check("one byte changed after the check = not sent", O.passed(f))
O.stamp(f, None); rules(A); check("a rule added or changed after the check = check again", O.passed(f))
G = [r for r in R0["rules"] if r["id"] == "glue-area"]; rules(G); rep = f.with_suffix(".glue.json"); w = lambda **k: rep.write_text(json.dumps(dict(sha=O.sha(f), **k)), encoding="utf8")
check("no glue report = refused", st(f, good)["glue-area"] == "FAIL")
w(joints=[dict(joint="holder>head", ok=False, why=["only 26 % of the pushed face touches"])]); check("a glue face that does not touch is refused (wobble head, 2026-12-30)", st(f, good)["glue-area"] == "FAIL")
w(joints=[dict(joint="cap>holder", ok=True, why=[])]); check("flat on flat passes", st(f, good)["glue-area"] == "OK")
f.write_bytes(f.read_bytes() + b" "); check("a report of another version of the file is refused", st(f, good)["glue-area"] == "FAIL")
import numpy as np, glue_area as GA
def slab(z0, z1, r=8., cone=0.):       # a round plate; cone > 0 = its underside is a cone (the hole in the head)
    k = 64; a = np.arange(k) * 2 * np.pi / k; ring = np.c_[r * np.cos(a), r * np.sin(a)]; v = np.r_[np.c_[ring, np.full(k, z0)], np.c_[ring, np.full(k, z1)], [[0, 0, z0 + cone], [0, 0, z1]]]; i = np.arange(k); j = (i + 1) % k; return v, np.r_[np.c_[j, i, np.full(k, 2 * k)], np.c_[i + k, j + k, np.full(k, 2 * k + 1)], np.c_[i, j, j + k], np.c_[i, j + k, i + k]]
M = dict(holder=GA.pts(*slab(0, 2)), flat=GA.pts(*slab(2.1, 6)), hole=GA.pts(*slab(2.1, 12, cone=6.))); check("tool: flat on flat passes, flat under a cone fails", [q["ok"] for q in GA.judge(M, ["holder>flat@0,0,1", "holder>hole@0,0,1"])] == [True, False])
print(f"{n[1]}/{n[0]} passed"); sys.exit(n[0] != n[1])
