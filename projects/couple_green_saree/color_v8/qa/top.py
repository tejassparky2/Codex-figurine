"""print the top-N qa_az spots with their worst finding.  usage: top.py qa.json [N] [head_x,head_y,head_z]"""
import sys, json, math
d = json.load(open(sys.argv[1])); N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
hc = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
F = d["findings"]
print("status", d.get("status"), "spots", len(d["spots"]), "fail", d.get("n_fail"), "warn", d.get("n_warn"),
      {k: v["status"] for k, v in d["checks"].items()})
for s in d["spots"][:N]:
    f = F[s["worst"]]
    near = "" if hc is None else ("FACE" if math.dist(s["at"], hc) < 12 else "body")
    print(f'{s["rank"]:3d} {s["score"]:7.2f} {near:4s} {",".join(s["checks"]):28s} n={s["n"]:2d} at=({s["at"][0]:.1f},{s["at"][1]:.1f},{s["at"][2]:.1f})  {f.get("check")}: {f.get("what", f.get("title", ""))[:60]} {f.get("value", "")}')
