# couple v3 print file: ready/v3/c4.npz (lash ends, eye dot, moustache top, beard corner), tilt -45, faces blocked for supports, settings as his Orca has them
cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/couple_hug_brown_blue; W=$C/ready/v3/w
$P scripts/fig.py export $C/JOB.yaml $W $W/n.npz --tilt -45 --no-gate --prefix sl | grep -E "T[1-4]|PAUSE|Hand|pause"
cp $W/sl-n-U1.3mf $W/HugCouple-150mm-U1.3mf; for x in finish.npy placement.json; do cp $W/sl-n-U1.3mf.$x $W/HugCouple-150mm-U1.3mf.$x 2>/dev/null; done
PA=$($P -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$W/sl-n-U1.3mf.placement.json'))['pauses']))"); echo pauses planned $PA
FACES=$C/ready/v3/faces.json PART=$W/HugCouple-150mm-U1.3mf bash scripts/print_chain.sh $W $C/ready/v3/HugCouple-150mm-U1-tilt45-READY-v3.3mf -45 "${1:-30.00:1 88.00:3}"
