cd C:/Users/tejas/Documents/figurines
while [ ! -f projects/_partmap/bust/views/dn315_sam3b.npz ]; do sleep 5; done
run() { nm=$1; shift; C:/Users/tejas/.venvs/e3d/Scripts/python.exe scripts/auto/partmap.py projects/couple_bust_glasses_saree/models/couple_bust_textured.glb projects/_partmap/bust/$nm.npz --job projects/couple_bust_glasses_saree/JOB.yaml --prompts projects/_partmap/bust/prompts_b.json --work projects/_partmap/bust --masks sam3 "$@" > projects/_partmap/bust/$nm.log 2>&1; C:/Users/tejas/.venvs/e3d/Scripts/python.exe scripts/qa/partmap_score.py projects/_partmap/bust/$nm.npz projects/couple_bust_glasses_saree/color_r3p/parts/groom.npz projects/couple_bust_glasses_saree/color_r3p/parts/bride.npz --names skin,black,white,brown,purple,orange,gold,red --overlay brush_gold=6 --skip white,red --name $nm --json projects/_partmap/bust/scores/$nm.json --save projects/_partmap/bust/scores/${nm}_diff.npz > projects/_partmap/bust/scores/$nm.txt 2>&1; }
run pm_v4 --tag sam3b
run pm_v4_a --tag sam3
run pm_v4_piece05 --tag sam3b --piece-mix 0.5
run pm_v4_votes_only --tag sam3b --wb 0.0001
run pm_v4_hidden1 --tag sam3b --hidden 1.0
