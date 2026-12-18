"""judge_sheets.py: a BLIND test set for a vision reviewer.  Every owner circle is drawn twice with the same camera: on the mesh he
rejected (a fault is there) and on the next, fixed mesh (it should be gone).  Items are shuffled and numbered; the key stays apart.
usage: python judge_sheets.py OUT_DIR [--px 320] [--per 8]      -> OUT_DIR/sheets/s01.jpg ..., OUT_DIR/key.json (do NOT show the key to the judge)
score: python judge_sheets.py OUT_DIR --score ANSWERS.json [...]   (answers: {"<item no>": {"fault": true|false, "type": "...", "sure": 0-3}})"""
import argparse, json, random, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
H = Path(__file__).parent
sys.path[:0] = [str(H), str(H.parent)]
from meshes import ROOT, QPAL, registry  # noqa: E402


def absn(p):
    return p if p[1:2] == ":" else str(ROOT / p)


def exists(p):
    p = absn(p); return Path(p).exists() or Path(p + ".packed.json").exists()


def build(a):
    import review_crops as RC
    out = Path(a.out); (out / "sheets").mkdir(parents=True, exist_ok=True)
    if a.sets:                                                 # extra cases: [{"job", "before", "after", "pal", "circles": FILE or list, "max": n}]
        circles = []
        for si, S in enumerate(json.loads(Path(a.sets).read_text())):
            C = S["circles"] if isinstance(S["circles"], list) else json.loads(Path(absn(S["circles"])).read_text())
            QPAL[S["job"]] = S["pal"]
            for c in C[:S.get("max", 999)]:
                circles.append(dict(set=S.get("set", 100 + si), job=S["job"], id=c.get("name", c.get("id")), at=c["at"], radius=min(c.get("radius") or 1.0, 2.0), feature=c.get("kind"),
                                    defect=c.get("kind"), before=S["before"], after=S.get("after")))
    else:
        _, circles = registry()
    items = []
    for c in circles:
        for role in ("before", "after"):
            p = c[role]
            if p and exists(p) and not (c["job"] == "white_tee_jeans" and role == "after"):
                items.append(dict(mesh=p, role=role, set=c["set"], id=c["id"], job=c["job"], at=c["at"], radius=c["radius"], feature=c["feature"], defect=c["defect"]))
    random.Random(7).shuffle(items)
    for i, it in enumerate(items):
        it["no"] = i + 1
    by = defaultdict(list)
    for it in items:
        by[it["mesh"]].append(it)
    pics = {}
    for p, L in by.items():
        z = np.load(absn(p)); names, hx = RC.hexes(QPAL[L[0]["job"]])
        C = RC.Crops(z["v"], z["f"], z["l"], hx, names.index("gold") if "gold" in names else -1)
        for it in L:
            half = max(3.0, 2.5 * (it["radius"] or 0)); it["half"] = half
            it["view"] = C.view(it["at"], max(1.5, half / 2)) if "view" not in it else it["view"]
            pics[it["no"]] = C.tiles(it["at"], half, a.px, view=None, label=f"#{it['no']}  window {2 * half:.0f} mm | {6 * half:.0f} mm")
        C.clay.ctx.release(); C.paint.ctx.release(); print(p, len(L), flush=True)
    nos = sorted(pics); per = a.per
    for k in range(0, len(nos), per):
        sh = Image.new("RGB", (2 * 3 * a.px + 8, (per // 2) * (a.px + 4)), "white")
        for j, n in enumerate(nos[k:k + per]):
            sh.paste(pics[n], ((j % 2) * (3 * a.px + 8), (j // 2) * (a.px + 4)))
        sh.save(out / "sheets" / f"s{k // per + 1:02d}.jpg", quality=92)
    (out / "key.json").write_text(json.dumps(items, indent=0))
    print(len(items), "items", -(-len(nos) // per), "sheets")


def score(a):
    key = {str(it["no"]): it for it in json.loads((Path(a.out) / "key.json").read_text())}
    ans = {}
    for f in a.score:
        ans.update(json.loads(Path(f).read_text()))
    T = defaultdict(lambda: [0, 0]); rows = []
    for n, it in key.items():
        if n not in ans:
            continue
        f = bool(ans[n].get("fault")); sure = ans[n].get("sure", 2)
        for g in ("all", "feat:" + str(it["feature"]), "def:" + str(it["defect"]), "job:" + it["job"]):
            T[(it["role"], g)][1] += 1; T[(it["role"], g)][0] += int(f)
        rows.append(dict(no=n, role=it["role"], id=it["id"], set=it["set"], fault=f, sure=sure, type=ans[n].get("type")))
    res = dict(doc="before = the mesh the owner circled (said fault = caught); after = the fixed mesh, same spot (said fault = false alarm, or not really fixed)",
               judged=len(rows), table={f"{r}|{g}": f"{v[0]}/{v[1]}" for (r, g), v in sorted(T.items())}, rows=rows)
    pairs = defaultdict(dict)
    for r in rows:
        pairs[(r["set"], r["id"])][r["role"]] = r["fault"]
    both = [v for v in pairs.values() if len(v) == 2]
    res["pairs"] = dict(n=len(both), right_both=sum(v["before"] and not v["after"] for v in both), fault_both=sum(v["before"] and v["after"] for v in both),
                        ok_both=sum((not v["before"]) and not v["after"] for v in both), wrong_way=sum((not v["before"]) and v["after"] for v in both))
    Path(a.json or (Path(a.out) / "judge_score.json")).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--px", type=int, default=320); a.add_argument("--per", type=int, default=8)
    a.add_argument("--sets"); a.add_argument("--score", nargs="*"); a.add_argument("--json"); a = a.parse_args()
    score(a) if a.score else build(a)
