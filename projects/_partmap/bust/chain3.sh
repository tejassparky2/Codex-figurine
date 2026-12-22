cd C:/Users/tejas/Documents/figurines
run() { nm=$1; shift; C:/Users/tejas/.venvs/e3d/Scripts/python.exe scripts/auto/partmap.py projects/couple_bust_glasses_saree/models/couple_bust_textured.glb projects/_partmap/bust/$nm.npz --job projects/couple_bust_glasses_saree/JOB.yaml --prompts projects/_partmap/bust/prompts_b.json --work projects/_partmap/bust --masks sam3 "$@" > projects/_partmap/bust/$nm.log 2>&1; C:/Users/tejas/.venvs/e3d/Scripts/python.exe scripts/qa/partmap_score.py projects/_partmap/bust/$nm.npz projects/couple_bust_glasses_saree/color_r3p/parts/groom.npz projects/couple_bust_glasses_saree/color_r3p/parts/bride.npz --names skin,black,white,brown,purple,orange,gold,red --overlay brush_gold=6 --skip white,red --name $nm --json projects/_partmap/bust/scores/$nm.json --save projects/_partmap/bust/scores/${nm}_diff.npz > projects/_partmap/bust/scores/$nm.txt 2>&1; }
run pm_v5 --tag sam3 --hidden-reach 0 --hidden 1.0
run pm_v5_votes_only --tag sam3 --hidden-reach 0 --hidden 1.0 --wb 0.0001
while [ ! -f projects/_partmap/bust/views/dn315_sam3c.npz ]; do sleep 5; done
run pm_v6 --tag sam3c --hidden-reach 0 --hidden 1.0
run pm_v6_piece05 --tag sam3c --hidden-reach 0 --hidden 1.0 --piece-mix 0.5
