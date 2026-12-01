#!/usr/bin/env python3
"""Face primitives per style from measured landmarks: JOB.yaml + measure.json -> a contacts file.

    python scripts/face_primitives.py projects/<job>/JOB.yaml intake/measure.json -o face_contacts.json
    python scripts/contacts.py apply face_contacts.json after_crease_cut.npz designed.npz --palette palette.json \
        --stage post
    python scripts/contacts.py specks designed.npz final.npz

What is drawn, and from which rule, is in pipeline/face.py.  Nothing here is a typed millimetre: sizes are the
measured opening times the ratios of docs/RULES.md 4.9 (pixar) / 4.10 (semi_real).  Read the notes it prints: they
name every trace marked `check`, every feature under a nozzle line, and anything it could not design.
Colour names in the contacts file are the JOB.yaml palette names; when the working model's palette.json uses other
names, pass `--names` to contacts.py only for colours the file does not define.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import face as FC  # noqa: E402
from pipeline import job as JB  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job"); ap.add_argument("measure"); ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--only", nargs="*", help="person ids")
    a = ap.parse_args(argv)
    job = JB.load(a.job)
    err, _ = JB.validate(job)
    if err:
        raise SystemExit("JOB.yaml has errors (fig.py validate):\n  " + "\n  ".join(err))
    meas = json.loads(Path(a.measure).read_text(encoding="utf-8"))
    if a.only:
        meas["heads"] = {k: v for k, v in meas.get("heads", {}).items() if k in a.only}
    d, notes, sizes = FC.design(meas, job)
    d["note"] = f"written by scripts/face_primitives.py from {a.measure}; style {job.get('style')}; apply with --stage post"
    Path(a.out).write_text(json.dumps(d, indent=1), encoding="utf-8")
    for pid, s in sizes.items():
        if s:
            print(f"{pid}: opening {s['opening_used_mm']} mm -> iris r {s['iris_radius_mm']} mm, lash {s['lash_mm']} mm, "
                  + (f"catchlight r {s['catchlight_radius_mm']} mm" if s.get("catchlight_radius_mm") else "no catchlight"))
    for n in notes:
        print("NOTE", n)
    print(f"{len(d['contacts'])} contacts -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
