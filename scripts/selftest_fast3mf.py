"""selftest_fast3mf.py OLD_mesh3mf.py OLD_fragile_gate.py FILE.3mf GCODE ... : the fast readers must give EXACTLY the same answer as the old ones"""
import sys, time, importlib.util, numpy as np; sys.path.insert(0, "scripts")
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
import mesh3mf as new, fragile_gate as fnew; old = load("m_old", sys.argv[1]); fold = load("f_old", sys.argv[2]); bad = 0
for p in sys.argv[3:]:
    if p.endswith("3mf"):
        new.read_3mf(p); t = time.time(); a = new.read_3mf(p); ta = time.time() - t; t = time.time(); b = old.read_3mf(p); tb = time.time() - t; ok = len(a.meshes) == len(b.meshes)
        for x, y in zip(a.meshes, b.meshes): ok &= np.array_equal(x.vertices, y.vertices) and np.array_equal(x.triangles, y.triangles) and x.paint_codes == y.paint_codes and x.object_id == y.object_id and (x.face_color_index is None) == (y.face_color_index is None) and (x.face_color_index is None or np.array_equal(x.face_color_index, y.face_color_index))
        ok &= a.filament_colour == b.filament_colour and a.build_items == b.build_items and a.colorgroup == b.colorgroup and a.obj_entry == b.obj_entry
    else:
        fnew.parse_gcode(p, "support interface"); t = time.time(); a = fnew.parse_gcode(p, "support interface"); ta = time.time() - t; t = time.time(); b = [q for q in fold.parse_gcode(p) if q[0].lower().startswith("support interface")]; tb = time.time() - t
        ok = len(a) == len(b) and all(x[0] == y[0] and x[1] == y[1] and np.array_equal(np.array(x[2]), np.array(y[2])) for x, y in zip(a, b))
    print("same" if ok else "DIFFERENT", "old %.1f s new %.2f s" % (tb, ta), p.split("/")[-1], flush=True); bad += not ok
print("PASS" if not bad else "FAIL"); sys.exit(bool(bad))
