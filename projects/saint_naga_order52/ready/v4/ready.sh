# saint v4: first swap as late as it can be (owner 2026-12-26 "make sainth pause comes as later it can", he is out until 17:30).  Same mesh and paint as v3, other heads:
# Dark Brown waits in the gold's head from the start (gold is needed only from layer 365), Orange -> Gold at layer 364 instead of Orange -> Dark Brown at 234
cd /c/Users/tejas/Documents/figurines; S=projects/saint_naga_order52; W=$S/ready/v4/w; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
$P scripts/export_paint.py $W/n.npz $W/Saint-130mm-U1.3mf --palette "#E6BAA8,#F07A1E,#BB1D11,#4C2C21" --to-slot 0,3,2,1,2,3,1 --no-gate < /dev/null | tail -2 | cut -c1-300
FACES=$S/ready/v4/face3.json PART=$W/Saint-130mm-U1.3mf bash scripts/print_chain.sh $W $S/ready/v4/Saint-130mm-U1-upright-READY-v4.3mf 0 "58.28:2 69.42:4 77.60:3"
