# a2_stripes.sh : scarf loop blue | grey edge straight as in the approved picture, two steps in the tail stripes, skin chip under the biscuit; then one smooth line there
cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=projects/scarf_lady_labrador/split8/v24
$P scripts/fold_pick.py $W/a1.npz $W/a2.npz $W/views.npz \
 "scF r=5 b=.15 base=.8 keep=.0005 5@274,342;323,266;363,209;374,192 3@240,321;292,245;333,188;342,171 5@scTop:351,464;298,541;252,603 3@scTop:322,443;269,519;219,592" \
 "scL r=1.6 b=.1 base=.5 keep=.001 3@339,505 4@339,484" "fr r=1.6 b=.1 base=.5 keep=.001 3@142,314 4@142,293" \
 "biscuitU r=2.2 b=.12 base=.1 keep=.001 0@347,231;380,170;360,190 4@323,156;231,173;300,158;335,143;430,150"
$P -c "
import numpy as np; from scipy.spatial import cKDTree; W='$W/'; v=np.load(W+'views.npz'); z=dict(np.load(W+'a2.npz')); C=z['v'][z['f']].mean(1); z['l']=z['l'].astype(np.int32)
p=np.array([v['scF'][y,x] for x,y in ((257,331),(307,255),(348,198),(330,225),(280,295))]+[v['scTop'][y,x] for x,y in ((336,453),(283,530),(235,597))]); np.savez(W+'keep_protect.npz',protect=z['protect']); z['protect']=~((cKDTree(p).query(C)[0]<2.2)&np.isin(z['l'],(3,5))); np.savez(W+'a2p.npz',**z)"
$P scripts/auto/edge_finish.py $W/a2p.npz $W/a3.npz --pal projects/scarf_lady_labrador/JOB.yaml --cover 0 --sigma .6,.4 --crumbs .5 2>/dev/null | tail -2
