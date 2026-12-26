# saint v6 (27 Dec 2026): v4 failed twice (layers 356 and 293): the Dark Brown part of the thin tower wall broke, the tower came off the plate and slid ~30 mm to the saint.
# Same mesh, paint and start spools as v4.  Tower BEHIND the saint (owner "I said to keep tower behind") on a part of the plate no tower has used, wider brim,
# wall printed by the skin spool on all layers; first swap as early as it can be (Orange ends at layer 230).   ready.sh a|b   (b = with inner ribs in the tower)
cd /c/Users/tejas/Documents/figurines; S=projects/saint_naga_order52; V=${1:-a}; W=$S/ready/v6/$V
TX=119 TY=188 TB=10 FACES=$S/ready/v4/face3.json PART=$W/Saint-130mm-U1.3mf bash scripts/print_chain.sh $W $W/Saint-130mm-U1-upright-READY-v6.3mf 0 "37.00:2 69.48:4 76.68:3"
