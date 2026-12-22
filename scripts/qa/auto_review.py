"""auto_review.py: the automatic reviewer.  Finds what the owner would circle BEFORE pictures go to him (owner 2026-12-18: "How can we
automate my manual review work").  Two steps, because measured on his 144 circles (docs/AUTO_REVIEW.md) the mesh checkers FIND the spots
(128/144) but cannot tell a fault from a clean edge (hundreds of findings on approved work), and a vision judge on close-ups can.

  step 1  python scripts/qa/auto_review.py MESH.npz OUT_DIR --pal "skin=#E6BAA8,black=#..." (or JOB.yaml) [--art approved.png]
          runs the mesh checkers side by side (bare_edge, wrong_colour, clay_snap --dry; reused as they are), joins their findings into
          SPOTS (findings closer than 1.2 mm = one spot), ranks them (checkers that agree, printable, area) and draws the top --top spots as
          numbered close-ups: clay | paint | paint wider, one camera, looking straight at the spot (scripts/qa/review_crops.py).
          -> OUT_DIR/candidates.json, sheets/sNN.jpg, JUDGE.md (the checklist built from his circles), art_vs_model.jpg with --art.
          exit 3 = waiting for the judge.
  judge   a Claude agent (Opus measured best) reads JUDGE.md, looks at every sheet with the Read tool and writes OUT_DIR/answers.json
          {"<no>": {"fault": true|false, "type": "...", "sure": 0-3, "why": "..."}}.  Never an outside service: the pictures stay here.
  step 2  python scripts/qa/auto_review.py MESH.npz OUT_DIR --answers OUT_DIR/answers.json [more.json]
          -> OUT_DIR/findings.json (location, type, mm2, checkers, picture) + findings.jpg (contact sheet of the confirmed spots).
          exit 1 = at least one confirmed fault (sure >= --sure) at print size (>= --print-mm2, 0.4 mm nozzle / 0.16 mm layer), 0 = clean.
Options: --zone x0,x1,y0,y1,z0,z1 (one head), --skip wrong_colour,clay_snap, --top 80, --reuse (keep checker outputs already in OUT_DIR).
"""
from __future__ import annotations
import argparse, json, subprocess, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "qa"), str(ROOT / "scripts")]
PY = sys.executable
CHECKLIST = """# Judge: what the owner circles (built from his 144 circles + docs/CIRCLE_LOG.md)

Each numbered item shows ONE spot, three tiles, same camera: LEFT bare clay (the sculpt) | MIDDLE the paint, same zoom | RIGHT the paint, 3x wider.
Blue corner ticks mark the middle: judge the paint inside and just round the ticks; the rest is context. Flat filament colours; 0.4 mm nozzle.
FAULT when at the spot you see:
1. LEAK: a colour past the sculpted line into the neighbour part (hair on skin, skin on hair / clothes, gold on skin, clothes colour on a hand).
2. BARE EDGE: a strip between the paint edge and the sculpted fold left in the neighbour's colour (skin rim along hair, brow / lash / collar / jewel wall left skin).
3. JAGGED: saw-teeth, steps, notches, frayed boundary where the sculpt shows a smooth line (hairline, beard, brow, cuff, hem).
4. OFF THE CLAY: paint edge not on the sculpted line of the clay tile, or sculpted clay (strands, brow ridge) sticking out past its paint.
5. SPECKS: dots, slivers, thin lines of a wrong colour inside another colour.
6. WRONG PART: a whole sculpted part in the wrong colour (thumb in clothes colour, bangles skin, a tooth skin, lips black).
7. FACE: eye white not a clean shape, iris not round, doubled catch-light, ragged / spiky lash, brow ragged or uneven, teeth not one clean band,
   moustache / beard thin, broken or with skin gaps.
OK when the paint is clean: smooth edges on the sculpted lines, no stray colour. Shading and clay facets are not faults. Faults far from the ticks do not count.
Write answers.json: {"<no>": {"fault": true|false, "type": "leak|bare edge|jagged|off clay|speck|wrong part|face|none", "sure": 0-3, "why": "<= 12 words"}} for EVERY item.
With art_vs_model.jpg (approved art | model front): also list under "regions": [{"what": "...", "art": "colour", "model": "colour"}] every part whose colour differs from the art.
"""


def run_checkers(a, out, names, hx):
    jobs = {}
    pal = ",".join(f"{n}={h}" for n, h in zip(names, hx)); zone = ["--zone=" + a.zone] if a.zone else []
    if "bare_edge" not in a.skip:
        jobs["bare_edge"] = ([PY, str(ROOT / "scripts/qa/bare_edge.py"), a.mesh, str(out / "bare_edge.json"), "--names", ",".join(names)] + zone, out / "bare_edge.json")
    if "wrong_colour" not in a.skip:
        (out / "wc").mkdir(exist_ok=True)
        jobs["wrong_colour"] = ([PY, str(ROOT / "scripts/qa/wrong_colour.py"), a.mesh, str(out / "wc"), "--no-sheet", "--palette", pal], out / "wc" / "wrong_colour.json")
    if "clay_snap" not in a.skip:
        jobs["clay_snap"] = ([PY, str(ROOT / "scripts/auto/clay_snap.py"), a.mesh, "-", "--dry", "--no-protect", "--findings", str(out / "clay_snap.json")] + zone, out / "clay_snap.json")
    np.load(a.mesh).close()                                    # a packed mesh is unpacked once here, not by three checkers at the same moment (2026-12-22: wrong_colour failed)
    P = {}
    for k, (cmd, f) in jobs.items():
        if a.reuse and f.exists():
            continue
        P[k] = (subprocess.Popen(cmd, cwd=str(ROOT), stdout=open(out / f"{k}.log", "w"), stderr=subprocess.STDOUT), time.time())
    for k, (p, t0) in P.items():
        try:
            p.wait(timeout=a.timeout)
        except subprocess.TimeoutExpired:
            p.kill(); print(f"{k}: stopped after {a.timeout} s (use --zone)")
        print(f"{k}: rc {p.returncode}, {time.time() - t0:.0f} s", flush=True)
    F = []
    for k, (_, f) in jobs.items():
        if not f.exists():
            print(f"{k}: NO OUTPUT (see {out / (k + '.log')})"); continue
        j = json.loads(f.read_text()); L = j if isinstance(j, list) else (j.get("findings") if isinstance(j.get("findings"), list) else j.get("list", []))
        n0 = len(F)
        for x in L:
            if not isinstance(x, dict) or x.get("at") is None:
                continue
            if a.zone:
                z = np.array(a.zone.split(","), float).reshape(3, 2)
                if not ((np.array(x["at"]) >= z[:, 0]) & (np.array(x["at"]) <= z[:, 1])).all():
                    continue
            mm2 = next((x[q] for q in ("mm2", "area_mm2", "area") if isinstance(x.get(q), (int, float))), None)
            strict = bool(x.get("printable", True)) and not x.get("hidden") and not x.get("declared") and not x.get("designed")
            F.append(dict(src=k, at=[float(v) for v in x["at"]], mm2=mm2, kind=str(x.get("check") or x.get("kind") or k), strict=strict, spread=float(x.get("spread_mm", 0) or 0)))
        print(f"{k}: {len(F) - n0} findings")
    return F


def spots(F, link=1.2):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    if not F:
        return []
    P = np.array([f["at"] for f in F]); pr = cKDTree(P).query_pairs(link, output_type="ndarray"); n = len(F)
    _, lab = connected_components(coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(n, n)), directed=False)
    S = []
    for g in range(lab.max() + 1):
        m = [F[i] for i in np.flatnonzero(lab == g)]; big = max(m, key=lambda x: x["mm2"] or 0)
        S.append(dict(at=big["at"], mm2=round(sum(x["mm2"] or 0 for x in m), 3), checkers=sorted({x["src"] for x in m}), kinds=sorted({x["kind"] for x in m}),
                      n=len(m), strict=sum(x["strict"] for x in m), extent=round(float(np.ptp(P[lab == g], axis=0).max()), 2)))
    S.sort(key=lambda s: (len(s["checkers"]), s["strict"] > 0, s["mm2"]), reverse=True)        # measured: 128/144 circles in the top 150 of a whole figure
    for i, s in enumerate(S):
        s["no"] = i + 1
    return S


def draw(a, out, S, hx, names):
    import review_crops as RC
    from PIL import Image
    z = np.load(a.mesh); C = RC.Crops(z["v"], z["f"], z["l"], hx, names.index("gold") if "gold" in names else -1)
    (out / "sheets").mkdir(exist_ok=True); (out / "crops").mkdir(exist_ok=True); px = a.px; pics = []
    for s in S[:a.top]:
        half = float(np.clip(max(3.0, s["extent"] * .75), 3.0, 6.0)); s["half_mm"] = half; s["view"] = [round(v, 1) for v in C.view(s["at"], max(1.5, half / 2))]
        im = C.tiles(s["at"], half, px, label=f"#{s['no']}  window {2 * half:.0f} mm | {6 * half:.0f} mm"); s["picture"] = f"crops/{s['no']:03d}.jpg"; im.save(out / s["picture"], quality=90); pics.append(im)
    for k in range(0, len(pics), 8):
        sh = Image.new("RGB", (2 * 3 * px + 8, 4 * (px + 4)), "white")
        for j, m in enumerate(pics[k:k + 8]):
            sh.paste(m, ((j % 2) * (3 * px + 8), (j // 2) * (px + 4)))
        sh.save(out / "sheets" / f"s{k // 8 + 1:02d}.jpg", quality=92)
    if a.art:                                                  # whole-figure look: approved art beside the model's front (region colours; the judge compares)
        art = Image.open(a.art).convert("RGB"); fr = C.paint.shot(0, None, 1200, 1500, fast=True); art = art.resize((int(art.width * 1500 / art.height), 1500))
        o = Image.new("RGB", (art.width + 1200, 1500), "white"); o.paste(art, (0, 0)); o.paste(fr, (art.width, 0)); o.save(out / "art_vs_model.jpg", quality=90)
    return -(-len(pics) // 8)


def step2(a, out):
    from PIL import Image
    S = json.loads((out / "candidates.json").read_text())["spots"]; ans = {}; regions = []
    for f in a.answers:
        j = json.loads(Path(f).read_text()); regions += j.pop("regions", []) if isinstance(j.get("regions"), list) else []; ans.update(j)
    shown = [s for s in S if "picture" in s]; missing = [s["no"] for s in shown if str(s["no"]) not in ans]
    F = []
    for s in shown:
        v = ans.get(str(s["no"]))
        if v and v.get("fault") and v.get("sure", 2) >= a.sure:
            F.append(dict(no=s["no"], at=s["at"], type=v.get("type"), why=v.get("why"), sure=v.get("sure", 2), mm2=s["mm2"], printable=bool(s["mm2"] >= a.print_mm2 or s["strict"]),
                          checkers=s["checkers"], kinds=s["kinds"], picture=s["picture"]))
    bad = [f for f in F if f["printable"]]
    (out / "findings.json").write_text(json.dumps(dict(mesh=a.mesh, judged=len(shown) - len(missing), not_judged=missing, findings=F, regions=regions,
                                                       verdict="HOLD" if bad or regions or missing else "PASS"), indent=1))
    if F:
        ims = [Image.open(out / f["picture"]) for f in F]; w, h = ims[0].size; sh = Image.new("RGB", (w, h * len(ims)), "white")
        for i, m in enumerate(ims):
            sh.paste(m, (0, i * h))
        sh.save(out / "findings.jpg", quality=90)
    for f in F:
        print(f"#{f['no']:3d} {str(f['type']):12s} sure {f['sure']} {f['mm2']:7.2f} mm2 at {np.round(f['at'], 1).tolist()}  {f['why'] or ''}  [{'+'.join(f['checkers'])}]")
    for r in regions:
        print("region:", r)
    print(f"{len(F)} confirmed of {len(shown)} spots ({len(bad)} at print size), {len(regions)} region colours differ from the art, {len(missing)} not judged -> {'HOLD' if bad or regions or missing else 'PASS'}")
    return 1 if bad or regions else (3 if missing else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh"); ap.add_argument("out"); ap.add_argument("--pal"); ap.add_argument("--art"); ap.add_argument("--zone"); ap.add_argument("--skip", default="")
    ap.add_argument("--top", type=int, default=80); ap.add_argument("--px", type=int, default=320); ap.add_argument("--reuse", action="store_true"); ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--answers", nargs="*"); ap.add_argument("--sure", type=int, default=2); ap.add_argument("--print-mm2", type=float, default=0.15, help="one 0.4 mm nozzle dot")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); a.skip = a.skip.split(",")
    if a.answers:
        sys.exit(step2(a, out))
    if not a.pal:
        sys.exit("--pal is needed for step 1")
    import review_crops as RC
    names, hx = RC.hexes(a.pal); t = time.time()
    S = spots(run_checkers(a, out, names, hx)); n = draw(a, out, S, hx, names)
    (out / "JUDGE.md").write_text(CHECKLIST, encoding="utf8")
    (out / "candidates.json").write_text(json.dumps(dict(mesh=a.mesh, pal=a.pal, zone=a.zone, spots=S), indent=0))
    print(f"{len(S)} spots, top {min(a.top, len(S))} drawn on {n} sheets in {out / 'sheets'} ({time.time() - t:.0f} s).  Next: a Claude agent judges them per {out / 'JUDGE.md'} -> answers.json, "
          f"then: auto_review.py {a.mesh} {a.out} --answers {out / 'answers.json'}")
    sys.exit(3)


if __name__ == "__main__":
    main()
