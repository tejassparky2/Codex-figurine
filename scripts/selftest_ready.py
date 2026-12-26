"""Offline tests of the last steps before a print (no network, no Orca, no customer data): each case plants a fault that once got through or could have.
    python scripts/selftest_ready.py            about 10 s"""
import io, json, os, subprocess, sys, tempfile, types, zipfile
from contextlib import redirect_stdout
from pathlib import Path
import numpy as np
H = Path(os.environ.get("SELFTEST_SCRIPTS") or Path(__file__).resolve().parent); sys.path[:0] = [str(H), str(H / "qa"), str(H / "auto")]; PY = sys.executable; R = []


def check(name, ok, detail=""): R.append(bool(ok)); print(f"  {'ok  ' if ok else 'FAIL'}  {name:<78} {detail}")


BARE = f"import sys; sys.path.insert(0, {str(H)!r}); import owner_rules as O, check_ready as C; O.judge = lambda *a, **k: (None, []); O.stamp = lambda *a: None; sys.exit(C.main(sys.argv[1:]))"     # check_ready without the owner rules: a test cube has no spools and no tower
def run(*c, **k):
    r = subprocess.run([PY, *map(str, c)], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", **k}); return r.returncode, r.stdout + r.stderr


def tower(n=30, step=1.):
    """a square column of n rings: colour 0 (one head all the way), colour 1 = a stripe that changes its head at half height"""
    V = np.array([[x, y, z * step] for z in range(n + 1) for x, y in ((0, 0), (10, 0), (10, 10), (0, 10))], float); F, L = [], []
    for z in range(n):
        for k in range(4):
            a, b = 4 * z + k, 4 * z + (k + 1) % 4; F += [[a, b, a + 4], [b, b + 4, a + 4]]; L += [int(k == 0)] * 2
    F += [[0, 2, 1], [0, 3, 2], [4 * n, 4 * n + 1, 4 * n + 2], [4 * n, 4 * n + 2, 4 * n + 3]]; L += [0] * 4; return V, np.array(F), np.array(L)


def project(path, V, F, codes, pauses=()):
    m = "<model><resources><object id=\"1\"><mesh><vertices>" + "".join(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>' for x, y, z in V) + "</vertices><triangles>" + "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"' + (f' paint_color="{p}"' if p else "") + "/>" for (a, b, c), p in zip(F, codes)) + "</triangles></mesh></object></resources></model>"
    g = "<custom_gcodes_per_layer><plate>" + "".join(f'<layer top_z="{z}" type="1" extruder="{h}" color="" extra="" gcode="M600"/>' for z, h in pauses) + "</plate></custom_gcodes_per_layer>"
    with zipfile.ZipFile(path, "w") as w: w.writestr("3D/Objects/a_1.model", m); w.writestr("Metadata/custom_gcode_per_layer.xml", g); w.writestr("Metadata/model_settings.config", f'<object id="1"><metadata key="name" value="t"/><metadata face_count="{len(F)}"/></object>')


def codes_of(path):
    import re
    s = zipfile.ZipFile(path).read("3D/Objects/a_1.model").decode(); return np.array([(re.search(r'paint_color="([^"]*)"', t) or [0, ""])[1] for t in re.findall(r"<triangle ([^>]*)/>", s)])


def test_patch(t):
    print("patch3mf: a repainted spot goes to the head that prints this colour AT THIS HEIGHT")
    V, F, L = tower(); z = V[F][:, :, 2].mean(1); codes = np.where(L == 0, "", np.where(z < 20, "8", "1C")); project(t / "r.3mf", V, F, codes, [(20, 4)]); np.savez(t / "o.npz", v=V, f=F, l=L)
    N = L.copy(); hi = np.flatnonzero((L == 0) & (z > 24) & (z < 26))[:3]; lo = np.flatnonzero((L == 0) & (z > 4) & (z < 6))[:3]; N[hi] = N[lo] = 1; np.savez(t / "n.npz", v=V, f=F, l=N, parent=np.arange(len(F))); rc, out = run(H / "patch3mf.py", t / "r.3mf", t / "o.npz", t / "n.npz", t / "p.3mf"); C = codes_of(t / "p.3mf") if rc == 0 else np.array([""] * len(F))
    check("above the pause: the upper head (the lower one prints most of the colour)", rc == 0 and (C[hi] == "1C").all(), str(set(C[hi]))); check("below the pause: the lower head", (C[lo] == "8").all(), str(set(C[lo]))); u = np.setdiff1d(np.arange(len(F)), np.r_[hi, lo]); check("nothing else changed", (C[u] == codes[u]).all())
    N = L.copy(); N[hi] = 2; np.savez(t / "n.npz", v=V, f=F, l=N, parent=np.arange(len(F))); rc, out = run(H / "patch3mf.py", t / "r.3mf", t / "o.npz", t / "n.npz", t / "q.3mf"); check("a colour the file does not have is refused", rc != 0 and not (t / "q.3mf").is_file(), out.strip()[-60:])


def test_slice(t):
    print("check_ready: only THIS slice counts")
    V, F, L = tower(4); project(t / "r.3mf", V, F, [""] * len(F)); g = "".join(f";LAYER_CHANGE\n;Z:{.16 * (k + 1):.2f}\n" + "G1 X1 Y1 E0.1\n" * 60 for k in range(30)); out = t / "s"; out.mkdir(); (out / "plate_1.gcode").write_text(g)
    fake = t / ("orca.bat" if os.name == "nt" else "orca.sh"); fake.write_text("@exit /b 1\r\n" if os.name == "nt" else "#!/bin/sh\nexit 1\n"); fake.chmod(0o755); rc, o = run(H / "check_ready.py", t / "r.3mf", "--out", out, ORCA_EXE=str(fake)); check("the slicer failed, an old slice lies in the folder: FAIL", rc != 0 and "PASS" not in o, o.strip()[-50:])
    (t / "g.gcode").write_text(g); rc, o = run("-c", BARE, t / "r.3mf", "--gcode", t / "g.gcode", "--faces", "none: test cube"); check("a good slice passes", rc == 0, o.strip()[-20:]); rc, o = run("-c", BARE, t / "r.3mf", "--gcode", t / "g.gcode"); check("nobody looked at the faces: FAIL", rc != 0 and "faces not looked at" in o); (t / "f.json").write_text(json.dumps(dict(stamp=[len(F), 0], rows=[dict(no=1, answer=None)]))); rc, o = run("-c", BARE, t / "r.3mf", "--gcode", t / "g.gcode", "--faces", t / "f.json"); check("a face row without an answer: FAIL", rc != 0 and "not answered" in o); (t / "f.json").write_text(json.dumps(dict(stamp=[len(F), 0], rows=[dict(no=1, answer="ok")]))); rc, o = run("-c", BARE, t / "r.3mf", "--gcode", t / "g.gcode", "--faces", t / "f.json"); check("every face row answered: pass", rc == 0, o.strip()[-20:]); project(t / "p.3mf", V, F, [""] * len(F), [(2, 1)]); rc, o = run("-c", BARE, t / "p.3mf", "--gcode", t / "g.gcode"); check("a pause that is missing in the G-code: FAIL", rc != 0)
    rc, o = run("-c", BARE, t / "p.3mf", "--gcode", t / "g.gcode", "--expect"); check("--expect with nothing = this file must not stop: FAIL", rc != 0 and "!= expected []" in o)


def test_publish(t):
    print("publish_file: the owner's alarm gets the pauses that are in the file")
    import publish_file as P, owner_rules as OR; OR.passed = lambda f: None; P.PRINT_NOW = t / "PRINT NOW"; P.PRINT_NOW.mkdir()     # the owner rules have their own test (selftest_owner_rules.py); never his real folder
    P.ROOT = t; P.LIST = t / "list.json"; P.LIST.write_text(json.dumps(dict(note="n", files={"a/b": {"printer": "U1", "file": "old.3mf"}}))); V, F, L = tower(4); project(t / "stop.3mf", V, F, [""] * len(F), [(2, 1)]); project(t / "free.3mf", V, F, [""] * len(F)); sent = []; site = {}
    def web(d=None):
        if d: sent.append(d); site.update(d["jobs"][0]["pieces"][0]); return {"ok": True, "kept": []}
        return {"jobs": [{"key": "a", "pieces": [dict(site)]}]}
    P.web = web
    def go(*a):
        sys.argv = ["publish_file.py", *map(str, a)]
        with redirect_stdout(io.StringIO()) as o:
            try: rc = P.main()
            except SystemExit as e: rc = e.code
        return rc, o.getvalue()
    ps = json.dumps([dict(h=1.5, out="Red", **{"in": "Black"}, layer=12)]); rc, o = go("set", "a/b", t / "stop.3mf", "--printer", "U1"); check("a file with a pause, --pauses forgotten: not published", rc not in (0, None) and not sent and "old.3mf" in P.LIST.read_text(), str(rc)[:60])
    rc, o = go("set", "a/b", t / "stop.3mf", "--printer", "U1", "--pauses", ps); check("with its pause: published and read back", rc == 0 and "PUBLISHED" in o and "stop.3mf" in P.LIST.read_text() and len(site["pauses"]) == 1)
    rc, o = go("set", "a/b", t / "free.3mf", "--printer", "U1", "--pauses", ps); check("a pause on the website that the file does not have: not published", rc not in (0, None) and "stop.3mf" in P.LIST.read_text()); rc, o = go("set", "a/b", t / "free.3mf", "--printer", "U1"); check("a file without pauses: published", rc == 0 and site["pauses"] == [])
    P.web = lambda d=None: {"ok": True, "kept": ["b"]} if d else {"jobs": [{"key": "a", "pieces": [dict(site)]}]}; rc, o = go("set", "a/b", t / "free.3mf", "--printer", "U1"); check("the website kept the old piece: reported, not called done", rc == 1 and "NOT OK" in o)


def test_tower(t):
    print("prime tower: behind the figure is the default (owner 2026-12-27)")
    with zipfile.ZipFile(t / "a.3mf", "w") as w: w.writestr("Metadata/project_settings.config", json.dumps(dict(wipe_tower_x=["200"], wipe_tower_y=["205"], prime_tower_brim_width="3", wipe_tower_cone_angle="0", different_settings_to_system=["wall_loops"])))
    rc, o = run(H / "set_tower_back.py", t / "a.3mf", t / "b.3mf"); c = json.loads(zipfile.ZipFile(t / "b.3mf").read("Metadata/project_settings.config")); check("x 119 y 188, brim 10, cone 20, all listed as changes", (c["wipe_tower_x"], c["wipe_tower_y"], c["prime_tower_brim_width"], c["wipe_tower_cone_angle"]) == (["119"], ["188"], "10", "20") and all(k in c["different_settings_to_system"][0] for k in ("wipe_tower_x", "wipe_tower_y")))


def test_fix(t):
    print("fix_spot: a named colour puts the border into the fold, and only there (0.1 mm = one triangle here)")
    try:
        import maxflow  # noqa: F401
        from fix_spot import Fixer
    except ImportError as e: print(f"  skip  ({e})"); return
    s = .1; X, Y = np.meshgrid(np.arange(0, 12.01, s), np.arange(0, 8.01, s), indexing="ij"); Z = 1.2 / (1 + np.exp(-(X - 6) / .09)) - .25 * np.exp(-((X - 5.75) / .15) ** 2); n, m = X.shape; V = np.c_[X.ravel(), Y.ravel(), Z.ravel()]; i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel(); F = np.vstack([np.c_[i, i + m, i + 1], np.c_[i + 1, i + m, i + m + 1]]); c = V[F].mean(1); good = (c[:, 0] > 5.75).astype(int); L = good.copy(); L[(np.abs(c[:, 1] - 4) < .8) & (c[:, 0] > 4.3) & (c[:, 0] < 5.75)] = 1
    f = Fixer(V, F, L); w = f.area; b0 = w[L != good].sum(); f.solve([5.2, 4, 0], 1.6, hints=[(np.array([4.7, 4, 0.]), 0), (np.array([6.6, 4, 1.2]), 1)]); b1 = w[f.L != good].sum(); check("a tab of the step's colour past its foot is taken back to the fold", b0 > 2 and b1 < .8, f"{b0:.2f} -> {b1:.2f} mm2")
    f = Fixer(V, F, good); f.solve([5.7, 4, 0], 1.6, hints=[(np.array([4.7, 4, 0.]), 0), (np.array([6.6, 4, 1.2]), 1)]); check("paint that already lies in the fold stays", w[f.L != good].sum() < .8, f"{w[f.L != good].sum():.2f} mm2"); f = Fixer(V, F, L); pr = np.ones(len(F), bool); f.solve([5.2, 4, 0], 1.6, hints=[(np.array([4.7, 4, 0.]), 0)], protect=pr); check("protected faces never change", (f.L == L).all())


def main():
    G = dict(patch=test_patch, slice=test_slice, publish=test_publish, tower=test_tower, fix=test_fix)
    for g in sys.argv[1:] or list(G):
        with tempfile.TemporaryDirectory() as t: sys.argv = sys.argv[:1]; G[g](Path(t))
    print(f"\n{sum(R)}/{len(R)} passed"); return 0 if all(R) else 1


if __name__ == "__main__": raise SystemExit(main())
