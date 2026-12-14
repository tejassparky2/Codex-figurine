"""qa_az: automatic A-Z colour reviewer, run BEFORE the owner sees renders (owner 2026-12-14: "auto checker a-z so we
get perfect colored in 1-2 try").

usage:
  qa_az.py model.npz OUT_DIR [--palette "skin=#E6BAA8,black=#0E0E10,..."|palette.json|circles.json]
           [--checks fast|all|topology,islands,...] [--config job_qa.json] [--declared declared.json]
           [--3mf part-U1.3mf] [--gcode plate_1.gcode --sliced sliced_or_READY.3mf --placement part.3mf.placement.json]
           [--accepted previous_accepted.npz --edit-zones "x,y,z,r;..."] [--art art_reg.json] [--no-html]

model.npz: v, f, l (per-face filament label; optional per-face arrays: sem, protect, person).
  protect = the job's designed-feature mask: config protect_mode "warn" keeps soft findings there (islands, strands,
  roughness, close-ups, clay) as warnings only; default "off" (calibration: the owner circles designed features too,
  "warn" cost 17 points of recall); person = one head per person for the head checks
  (couples / families print as one piece); config "heads": [[x,y,z,r],...] overrides.
Ranking: findings of several checks within 1 mm form a SPOT; the report shows the top-5 spots (calibration: spots rank
the owner's circles far higher than single findings). Config {"verdict": {"mode": "spots", "spot_fail": T}} makes the
banner a gate: hard checks (topology, labels, eyes, contacts, art, decode3mf, gcode, regression) or a spot >= T FAIL.
Config {"printproof": true} adds the independent printproof decoder to the 3MF check (~25 s).
Writes OUT/qa_report.html (banner, pills, top-5 crops, 8-angle sheet) and OUT/qa.json. Exit 0 PASS/WARN, 2 FAIL.
Checks (ids): topology labels islands thin roughness contacts eyes sawtooth hidden clay art decode3mf gcode regression
(+ optional "autocheck": scripts/autocheck.py report-only GPU tiles, slow; add it with --checks all,autocheck).
"fast" = the mesh-only checks (no renders, ~10-60 s); "all" adds the close-up views, hidden zones, clay_check (GPU-light,
head box) and every print check whose inputs are given.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))

from qa_az.runner import run, load_config, DEFAULT_ORDER, FAST  # noqa: E402
from qa_az.core import Palette  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"); ap.add_argument("out")
    ap.add_argument("--palette"); ap.add_argument("--config")
    ap.add_argument("--checks", default="all")
    ap.add_argument("--declared"); ap.add_argument("--3mf", dest="threemf")
    ap.add_argument("--gcode"); ap.add_argument("--sliced"); ap.add_argument("--placement")
    ap.add_argument("--accepted"); ap.add_argument("--edit-zones")
    ap.add_argument("--art"); ap.add_argument("--no-html", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    if a.checks.startswith("all"):
        checks = DEFAULT_ORDER + [c for c in a.checks.split(",")[1:] if c not in DEFAULT_ORDER]
    elif a.checks == "fast":
        checks = FAST + (["decode3mf"] if a.threemf else []) + (["gcode"] if a.gcode else []) + \
                 (["regression"] if a.accepted else [])
    else:
        checks = a.checks.split(",")
    print(f"qa_az {a.model}: {len(checks)} checks")
    res = run(a.model, palette=a.palette, cfg=cfg, checks=checks, threemf=a.threemf, gcode=a.gcode, sliced=a.sliced,
              placement=a.placement, accepted=a.accepted, edit_zones=a.edit_zones, declared=a.declared, art=a.art,
              out=a.out, html=not a.no_html, config_file=a.config)
    print(f"{res['status']}: {res['n_fail']} failing finding(s), {res['n_warn']} warning(s), {res['runtime_s']:.0f} s"
          f" -> {Path(a.out) / 'qa_report.html'}")
    print(f"  {len(res.get('spots', []))} spot(s); the top 10 (several checks agreeing on one place rank first):")
    for sp in res.get("spots", [])[:10]:
        f = res["ranked"][sp["worst"]]
        print(f"  #{sp['rank']} score {sp['score']:6.2f} [{','.join(sp['checks'])}] {f.kind[:44]:44s} {f.value:.4g} "
              f"{f.unit} (thr {f.threshold:.4g}) at {[round(x, 2) for x in f.at]}")
    return 2 if res["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
