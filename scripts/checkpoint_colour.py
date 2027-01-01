"""checkpoint_colour.py : a fixed point of the colouring, to go back to and to measure every later change against (owner 2027-01-02: "Our coloring has came very far and very good ... make a checkpoint on current version").

  checkpoint_colour.py save NAME --jobs job1,job2,...     keeps the reference models (input + accepted result) in archive/checkpoints/NAME (local), runs the two automatic steps with today's tools and keeps their results,
                                                          and writes docs/checkpoints/NAME.json (tool marks, Python packages, numbers: pushed)
  checkpoint_colour.py test NAME [--job J]                the same two steps with the tools as they are NOW: how many mm2 get another colour than in the checkpoint; exit 1 when a model is worse than --max % of its surface
  checkpoint_colour.py tools NAME                         which tool files changed since the checkpoint
Go back: git worktree add ../figurines_NAME NAME (the tag), nothing here is touched.
Steps tested: scripts/auto/tex_cut.py (body from Tripo's colours) and scripts/auto/edge_finish.py (clean edges).  The hand-guided steps (spot_fix, eye_cut, poly_paint) are kept as their accepted result."""
import argparse, hashlib, json, shutil, subprocess, sys, time; from pathlib import Path; import numpy as np; from scipy.spatial import cKDTree
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R), str(R / "scripts")]; import npz_store  # noqa: F401,E402
TOOLS = ["scripts/auto/*.py", "scripts/qa/*.py", "scripts/quick_*.py", "scripts/colour_*.py", "scripts/export_paint.py", "scripts/owner_rules.py", "scripts/check_ready.py", "pipeline/*.py", "docs/FAST_COLOUR_METHOD.md", "docs/FACE_LESSONS.md", "docs/LESSONS_ALL.md", "docs/PROVEN_METHODS.md", "docs/OWNER_PRINT_RULES.json"]
marks = lambda: {str(p.relative_to(R)).replace("\\", "/"): hashlib.sha1(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12] for g in TOOLS for p in sorted(R.glob(g))}
def steps(d, out):
    """runs tex_cut + edge_finish on one reference model, returns seconds"""
    pal = (d / "pal.txt").read_text().strip(); t = {}
    for n, c in (("a1", ["scripts/auto/tex_cut.py", d / "mesh.npz", out / "a1.npz", d / "colours.json"]), ("e1", ["scripts/auto/edge_finish.py", out / "a1.npz", out / "e1.npz", "--pal", pal])):
        s = time.time(); r = subprocess.run([sys.executable, *map(str, c)], cwd=R, capture_output=True, text=True, encoding="utf8", errors="replace", stdin=subprocess.DEVNULL); t[n] = round(time.time() - s)
        if r.returncode: sys.exit(f"{c[0]} stopped on {d.name}: " + (r.stderr or r.stdout)[-600:])
    return t
def tri(p): z = np.load(p); v, f = z["v"].astype(float), z["f"]; a = v[f]; return a.mean(1), np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) / 2, z["l"].astype(int)
def differ(new, old):
    c, a, l = tri(new); C, _, L = tri(old); d, i = cKDTree(C).query(c, workers=-1); w = l != L[i]; return float(a[w].sum()), float(a.sum())
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("do", choices=["save", "test", "tools"]); p.add_argument("name"); p.add_argument("--jobs", default=""); p.add_argument("--job"); p.add_argument("--max", type=float, default=.15); p.add_argument("--note", default=""); a = p.parse_args(); K = R / "archive/checkpoints" / a.name; J = R / "docs/checkpoints" / f"{a.name}.json"
    if a.do == "save":
        if J.exists(): sys.exit(f"{J} exists: a checkpoint is never overwritten, take another name")
        D = dict(name=a.name, note=a.note, at=time.strftime("%Y-%m-%d %H:%M"), commit=subprocess.run(["git", "rev-parse", "HEAD"], cwd=R, capture_output=True, text=True).stdout.strip(), python=sys.version.split()[0], tools=marks(), packages=subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True).stdout.split("\n"), models={})
        for q in a.jobs.split(","):
            j, fin = (q.split(":") + [""])[:2]; S = R / "projects" / j; d = K / j; d.mkdir(parents=True, exist_ok=True)
            for s, n in ((S / "intake/mesh.npz", "mesh.npz"), (S / "color_r1/colours.json", "colours.json"), (S / "color_r1/pal.txt", "pal.txt"), (S / fin, "accepted.npz")): shutil.copy2(s, d / n)
            t = steps(d, d); z = np.load(d / "accepted.npz"); m, tot = differ(d / "e1.npz", d / "accepted.npz"); D["models"][j] = dict(accepted=fin, triangles=int(len(z["f"])), colours=int(len(np.unique(z["l"]))), seconds=t, automatic_right_pct=round(100 * (1 - m / tot), 2), surface_mm2=round(tot)); print(j, D["models"][j], flush=True)
        J.parent.mkdir(exist_ok=True); J.write_text(json.dumps(D, indent=1), encoding="utf8"); print("saved", J); return
    D = json.loads(J.read_text(encoding="utf8"))
    if a.do == "tools":
        now = marks(); ch = [k for k in now if k in D["tools"] and now[k] != D["tools"][k]]; print("changed since the checkpoint:", ch or "nothing"); print("new:", [k for k in now if k not in D["tools"]] or "nothing"); print("gone:", [k for k in D["tools"] if k not in now] or "nothing"); return
    bad = 0; T = K / "_now"
    for j in [a.job] if a.job else D["models"]:
        o = T / j; o.mkdir(parents=True, exist_ok=True); t = steps(K / j, o); m1, tot = differ(o / "a1.npz", K / j / "a1.npz"); m2, _ = differ(o / "e1.npz", K / j / "e1.npz"); n, _ = differ(o / "e1.npz", K / j / "accepted.npz"); right = 100 * (1 - n / tot); was = D["models"][j]["automatic_right_pct"]; f = right < was - a.max; bad += f
        print(f"{'WORSE' if f else 'ok   '} {j}: body {m1:.1f} mm2, edges {m2:.1f} mm2 other than in the checkpoint ({100 * m2 / tot:.3f} %); right without any help {right:.2f} % (checkpoint {was:.2f} %); {t}", flush=True)
    shutil.rmtree(T, ignore_errors=True); print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
if __name__ == "__main__": main()
