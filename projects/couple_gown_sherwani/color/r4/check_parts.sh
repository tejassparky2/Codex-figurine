# quick leak check on working parts (same autocheck call as fig.py gate), no export / slice
# usage: bash r4/check_parts.sh PARTS_DIR OUT_DIR
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; S=/c/Users/tejas/Documents/figurines/scripts
mkdir -p $2
echo '{"palette": ["#E6BAA8", "#0E0E10", "#FFFFFF", "#FFCC33", "#854C83"]}' > $2/palette.json
for n in bride groom; do
  $P -c "import numpy as np; z=np.load('$1/$n.npz'); np.save('$2/${n}_protect.npy', np.asarray(z['protect'],bool))"
  $P $S/autocheck.py $1/$n.npz --palette $2/palette.json --report $2/${n}_autocheck.json --sheet $2/${n}_autocheck \
     --kinds island,strand,jaggy,contact --protect $2/${n}_protect.npy > $2/${n}_autocheck.log 2>&1
  $P -c "
import json; f=json.load(open('$2/${n}_autocheck.json'))['rounds'][0]
b=[x for x in f if x['kind'] in ('island','strand','contact') and x['area_mm2']>=0.5]
print('$n', len(f), 'findings,', len(b), 'leaks >= 0.5 mm2')"
done
