# be.sh IN.npz SUFFIX [more]: bare_edge on the beach couple (run from the repo root)
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=projects/beach_couple_wave/ready; m=$1; s=$2; shift 2
$PY scripts/qa/bare_edge.py $m $R/sweep/be$s.json --names skin,black,white,shorts --sheet $R/sweep/be$s.jpg --palette "#C1A084,#303036,#F4F4F2,#DEA485" --top 36 "$@"
