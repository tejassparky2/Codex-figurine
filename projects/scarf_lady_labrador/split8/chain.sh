# chain.sh : scarf edges -> biscuit / mouth joint -> clean meshes (lady_c.npz, dog_c.npz).  Run from the repo root
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; O=projects/scarf_lady_labrador/split8; set -o pipefail
$P -u $O/e_stripes.py $O/parts/lady_t.npz $O/lady_a.npz 95.9 | grep -E "whisk|top|open" && $P $O/f_biscuit.py $O/lady_a.npz $O/parts/dog_t.npz $O/lady_b.npz $O/dog_b.npz .2 | grep -E "bodies|overlap" || exit 1
(cd projects/scarf_lady_labrador; bash split8/clean.sh split8/lady_b.npz split8/lady_c.npz | grep -E "faces|rw" & bash split8/clean.sh split8/dog_b.npz split8/dog_c.npz | grep -E "faces|rw" & wait)
$P scripts/quick_render.py $O/st $O/lady_c.npz --pal projects/scarf_lady_labrador/JOB.yaml --size 1000x1000 --shot a:0:-50,-5,-60,30,60,105 --shot b:-45:-42,-17,-60,10,68,93 --shot c:-20:-48,-13,-60,10,38,73 --shot d:20:-50,-25,-60,10,55,80 | tail -1 && $P -c "
from PIL import Image
o=Image.new('RGB',(2000,2000)); [o.paste(Image.open('$O/st_%s.png'%n).convert('RGB').resize((1000,1000)),(1000*(i%2),1000*(i//2))) for i,n in enumerate('abcd')]; o.save('$O/st2.jpg')"
echo CHAIN_DONE
