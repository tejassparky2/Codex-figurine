#!/bin/bash
# injected faults in the FACE zone of accepted finals -> wrong_colour recall per class.  usage: face_inject.sh W C names...
W=$1; C=$2; shift 2
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
for n in "$@"; do
  D=$W/inj/$n; mkdir -p $D
  read ZONE PAL < <($PY - $C $n <<'P'
import sys, json, numpy as np
C, n = sys.argv[1:3]
z = np.load(f"{C}/{n}.npz"); m = json.load(open(f"{C}/{n}.json"))
V = z["v"].astype(float); F = z["f"]; L = z["l"]; cen = V[F].mean(1)
H = V[:, 2].max() - V[:, 2].min()
wi = m["names"].index("white") if "white" in m["names"] else 2
top = (L == wi) & (cen[:, 2] > V[:, 2].min() + 0.55 * H)
# eye whites / teeth: small white pieces high up; the head centre = their median
c = np.median(cen[top], 0) if top.sum() > 50 else np.array([np.median(cen[:, 0]), np.median(cen[:, 1]), V[:, 2].max() - 0.15 * H])
r = 0.13 * H
print("%.1f,%.1f,%.1f,%.1f,%.1f,%.1f" % (c[0] - r, c[0] + r, V[:, 1].min(), c[1] + 0.06 * H, c[2] - r, c[2] + r),
      ",".join(f"{a}={b}" for a, b in zip(m["names"], m["hexes"])))
P
)
  echo "$n zone $ZONE"
  $PY scripts/qa/inject_faults.py $C/$n.npz $D --n 12 --seed 1 --spacing 3 --zone=$ZONE --classes leak,halo,jitter,strand,deleted 2>&1 | grep -v "^$"
  [ -f $D/good.json ] || $PY scripts/qa/wrong_colour.py $C/$n.npz $D/wc_good --palette "$PAL" --no-sheet --findings-json $D/good.json --fixture good > $D/wc_good.log 2>&1
  for cls in leak halo jitter strand deleted; do
    f=$D/${n}__$cls
    [ -f $f.json ] || $PY scripts/qa/wrong_colour.py $f.npz $D/wc_$cls --palette "$PAL" --no-sheet --findings-json $f.json > $D/wc_$cls.log 2>&1
  done
  $PY scripts/qa/inject_faults.py score $D/truth.json $D/${n}__*.json --baseline $D/good.json --out $D/score.json
done
