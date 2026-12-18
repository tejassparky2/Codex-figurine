"""Build the mesh + circle registry from docs/perfect_colour/circles_inventory.json (read-only)."""
import json
from pathlib import Path

ROOT = Path("C:/Users/tejas/Documents/figurines")
OUT = ROOT / "projects/_perfect_colour_review/work/circle_recall"   # durable copy (the 2026-12-15 Temp scratchpad is gone)
WCD = "C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/wc"
USABLE = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16]

FX = json.loads((ROOT / "scripts/qa_az/fixtures.json").read_text())
FXPAL = {s["figurine"]: s["palette"] for s in FX["sets"]}
JOBY = {"couple_gown_sherwani": "projects/couple_gown_sherwani/JOB.yaml",
        "football_dad_son": "projects/football_dad_son/JOB.yaml",
        "couple_green_saree": "projects/couple_green_saree/JOB.yaml",
        "seated_sweatshirt_mala": "projects/seated_sweatshirt_mala/JOB.yaml",
        "white_tee_jeans": "projects/white_tee_jeans/JOB.yaml"}
QPAL = dict(FXPAL)
QPAL["white_tee_jeans"] = "skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,jeans=#01387B"   # JOB.yaml: Apricot/Black/Pure White/Royal Blue (pipeline/rules.py SHELF)
QPAL["saint_serpent_throne"] = WCD + "/saint_palette.json"


def rel(p):
    p = str(p).replace("\\", "/")
    r = str(ROOT).replace("\\", "/") + "/"
    return p[len(r):] if p.startswith(r) else p


def registry():
    inv = json.loads((ROOT / "docs/perfect_colour/circles_inventory.json").read_text())
    meshes = {}   # rel path -> dict(job, roles set)
    circles = []
    for si in USABLE:
        s = inv["sets"][si]
        job = s["job"]
        B = {k: rel(v["path"]) for k, v in s["before_mesh"].items()}
        A = {k: rel(v["path"]) for k, v in (s.get("after_mesh") or {}).items()}
        for role, D in (("before", B), ("after", A)):
            for part, p in D.items():
                m = meshes.setdefault(p, dict(job=job, roles=set(), sets=set()))
                m["roles"].add(role); m["sets"].add(si)
        for c in s["circles"]:
            part = c.get("part")
            if part is None:
                if len(B) == 1:
                    part = list(B)[0]
                elif job == "saint_serpent_throne":
                    part = "serpent" if c["id"].startswith("hood") else "saint"
            r = c.get("radius")
            circles.append(dict(set=si, job=job, round=s.get("round"), id=c["id"], at=c["at"],
                                radius=float(r) if r is not None else None, note=c.get("note", ""),
                                feature=c.get("feature_class_guess"), defect=c.get("defect_class_guess"),
                                part=part, before=B[part], after=A.get(part)))
    return meshes, circles


if __name__ == "__main__":
    m, c = registry()
    print(len(m), "meshes", len(c), "circles")
    for p, d in m.items():
        print(sorted(d["roles"]), d["job"], p)
