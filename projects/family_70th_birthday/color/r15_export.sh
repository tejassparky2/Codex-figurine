#!/bin/sh
# Family 70th round 14: Fable's color_r14/final_r14.npz -> parts -> topology -> U1 export -> sliced gate -> verify
cd "$(dirname "$0")" || exit 1
P=~/.venvs/e3d/Scripts/python.exe
set -e
[ -f whole/final_cut_r14.npz ] || mv whole/final_cut.npz whole/final_cut_r14.npz
cp ../color_r14/final_r15.npz whole/final_cut.npz
$P build_parts.py whole/final_cut.npz 2>&1 | grep -E "faces .*open edges|pinch" || true
$P - <<'PY'
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
for nm in ["grandpa","grandma","dad","girl","mom","boy"]:
    p=f"parts/{nm}.npz"; z=dict(np.load(p)); V=z["v"]; F=z["f"].astype(np.int64); nv=len(V)
    e=np.r_[F[:,[0,1]],F[:,[1,2]]]
    _,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(nv,nv)),directed=False)
    fl=lab[F[:,0]]; cnt=np.bincount(fl)
    if (cnt>0).sum()>1:
        keep=fl==cnt.argmax(); nf=len(F)
        per={k:v for k,v in z.items() if k not in ("v","f") and hasattr(v,"__len__") and len(v)==nf}
        used=np.unique(F[keep]); rm=-np.ones(nv,np.int64); rm[used]=np.arange(len(used))
        z["v"]=V[used]; z["f"]=rm[F[keep]].astype(z["f"].dtype)
        for k,v in per.items(): z[k]=v[keep]
        np.savez(p,**z); print(nm, "extra bodies dropped:", sorted(cnt[cnt>0].tolist())[:-1])
PY
MICRO=0.0003 $P fix_parts_topology.py grandpa grandma dad mom boy 2>&1 | grep -v "pass " | grep -E "^[a-z]+:" || true
MICRO=0.0003 $P fix_parts_topology.py girl 2>&1 | grep -v "pass " | grep -E "^[a-z]+:" || true
rm -f parts/*.bak.npz
$P tools_ac/split_pinch.py parts/grandpa.npz parts/grandma.npz parts/dad.npz parts/girl.npz parts/mom.npz parts/boy.npz | grep "now"
$P tools_ac/drop_micro_bodies.py parts/*.npz
$P export_parts.py 2>&1 | grep -E "^wrote|pause\(s\)" || true
M=../models/parts
for n in Grandpa Grandma Dad Girl Mom Boy; do
  $P ../../../scripts/print_gate.py $M/Family70-$n-U1.3mf --base --tilt-x 0 --slice > $M/Family70-$n-U1_gate.txt 2>&1 || true
  echo "$n: $(grep -E '^RESULT' $M/Family70-$n-U1_gate.txt) $(grep -E 'wrong tool' $M/Family70-$n-U1_gate.txt | sed 's/.*(\(.*\))/\1/')"; grep -E "^  FAIL" $M/Family70-$n-U1_gate.txt || true
  $P ../../../scripts/verify_3mf.py $M/Family70-$n-U1.3mf 2>&1 | grep -E "watertight|W x D" || true
done
